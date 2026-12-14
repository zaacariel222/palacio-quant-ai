# CONTINUOUS_OPS — Funcionamento contínuo experimental — Fase 05.2 (W5)

Data: 13/12/2026. Trabalhador W5 — Quant Research Lab, Palácio Quant AI.
Usuário: Isaac Ariel (Palácio Digital, GitHub `zaacariel222`).

> **Âmbito:** desenho e protótipo **experimental**, separado do backend oficial. Python puro (stdlib), sem rede, sem credenciais, sem dinheiro real, sem tocar no backend, sem ler o banco oficial, sem operar. O worker processa apenas itens experimentais locais. Nada aqui é operação contínua do sistema oficial — é o desenho de como uma operação contínua *poderia* funcionar, testado sobre ficheiros locais.

## 1. Desenho

```
enfileirar  →  queue.jsonl  →  run_cycle()  →  ledger.jsonl  →  evaluate()
                                  │                 │
                                  ▼                 ▼
                              state.json      relatório 1h/24h/7d/30d
                              (trava de       (só leitura do ledger)
                              integridade)
```

| Componente | Ficheiro | Papel |
|---|---|---|
| Fila persistente | `queue.jsonl` | Um objeto JSON por linha: `id`, `created_at`, `payload`. Append-only; sobrevive a reinícios. |
| Estado | `state.json` | `processed_ids` (ordenados), contadores, `cycles_run`, `last_item_id`, `stopped`. Escrita atómica (temporário + `os.replace`). |
| Ledger | `ledger.jsonl` | Uma linha por item processado: `item_id`, `started_at`/`finished_at` (epoch), `duration_s`, `status` (`ok`/`error`), `result`. Append-only; é a única fonte da avaliação. |
| Pedido de parada | `stop.flag` | Ficheiro-sentinela. Criado por `request_stop()`, removido por `resume()`. |

## 2. Ciclo de trabalho (`worker.py::run_cycle`)

1. Lê o estado (ou estado vazio, se é a primeira execução).
2. Lê a fila por ordem de chegada.
3. Antes de cada item, verifica `stop.flag`: se existir, para e grava o estado — a parada é segura (ver §4).
4. Se o `id` já está em `processed_ids`, ignora o item (`skipped_duplicates`) — **a trava de integridade: nenhum item é processado duas vezes**, mesmo que seja re-enfileirado ou que o worker reinicie.
5. Processa o item com o `handler` injetado (por defeito, `default_handler`, que só regista o item — sem efeitos externos). Um erro num item é registado no ledger como `error` e **não derruba o ciclo**.
6. Acrescenta a linha ao ledger, atualiza o estado em memória e, no fim do ciclo, grava `state.json` atomicamente.

O processamento real é injetado como função (`handler(item) -> dict`) para que os testes usem um handler falso e nenhuma lógica experimental fique acoplada a efeitos externos.

## 3. Trava de integridade — por que não há duplicação

- A identidade é o `id` do item (UUID por defeito, ou dado por quem enfileira).
- `processed_ids` é persistente e só cresce; o teste `test_trava_de_integridade_nao_reprocessa` verifica: segundo ciclo sobre a mesma fila → 0 processados, 1 ignorado; item duplicado re-enfileirado → também ignorado; o ledger continua com 1 linha.
- O estado sobrevive a reinício (`test_estado_sobrevive_a_reinicio`): é lido do disco a cada ciclo.
- Limitação conhecida: a trava é por `id` dentro de um diretório de trabalho. Dois diretórios de trabalho diferentes têm estados diferentes — não é uma trava distribuída nem substitui a concessão (`Lease`) do backend oficial. **Não verificado** contra concorrência de dois processos no mesmo diretório (fora do âmbito do protótipo; ver §6).

## 4. Parada e retomada seguras

- **Parada:** `request_stop(workdir)` cria `stop.flag`. O worker termina o item em curso e para antes do próximo — nunca a meio de um item. O estado gravado regista `stopped: True` e `last_item_id`, por isso a retomada sabe onde parou.
- **Retomada:** `resume(workdir)` remove `stop.flag`. O ciclo seguinte continua a fila a partir do ponto em que parou; os itens já processados são ignorados pela trava (§3) e os restantes são processados. Testado em `test_parada_a_meio_da_fila_nao_perde_itens` (pedido de parada durante o ciclo: 1 item terminado, 2 adiados, depois processados na retomada; total final 3, sem perda nem duplicação).
- **CLI:** `python3 worker.py --dir <dir> stop|resume|cycle|evaluate|enqueue`.

## 5. Avaliação 1h/24h/7d/30d — relatório, não medição do sistema

`evaluate(ledger_path, now)` lê **apenas o ledger experimental** e devolve, por janela (1h, 24h, 7d, 30d — as mesmas janelas de `evaluation.py::window_report`, só como referência de janela):

- `entries` (itens no ledger dentro da janela), `ok`, `errors`;
- `success_rate` (`ok/entries`) — **`None` quando não há itens: "sem amostra", nunca 0% inventado**;
- `mean_duration_s` — `None` sem amostra.

Isto é um relatório sobre o ledger experimental. **Não mede o sistema oficial, o mercado, nem nenhuma estratégia.** Não há PnL, retorno ou rentabilidade neste relatório — o worker não opera.

## 6. Testes

`python3 -m unittest` em `lab/continuous/` — **10 testes, todos passaram** (ver §7). Cobrem: persistência da fila, processamento único, trava de integridade (incl. duplicado re-enfileirado), sobrevivência do estado a reinício, parada segura e retomada (incl. parada a meio da fila), isolamento de erro por item, janelas de avaliação e "sem amostra não inventa taxa".

## 7. Resultados comprovados (13/12/2026)

- `python3 -m unittest -v` em `lab/continuous/`: **10 testes, OK, 0,008 s, exit 0**.
- Protótipo: `worker.py` (~280 linhas), `test_continuous.py` (~200 linhas), este documento.
- **Não verificado / não feito:** execução contínua real de longa duração (o protótipo corre ciclos discretos, não um daemon); concorrência de dois processos no mesmo diretório; retoma após falha a meio da escrita do estado (a escrita é atómica, mas o cenário de falha não foi testado por injeção de falha); qualquer ligação ao backend oficial (propositadamente ausente).
- Nenhum resultado financeiro, nenhuma rentabilidade, nenhuma operação real.
