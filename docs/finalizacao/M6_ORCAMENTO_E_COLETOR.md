# M6 - Orçamento automático e coletor prospectivo robusto

Branch `claude/m6-orcamento-coletor` (a partir de 8f6ca44). Somente simulação. Nenhuma chamada paga, nenhuma rede real, nenhum dinheiro real, nenhum merge/deploy.

## 1. Missão 3 - consumo de IA lido automaticamente

**Antes:** `Guarda.producao_hoje_usd` e `producao_mes_usd` (pago_t.py) eram digitados por quem executava.
**Agora:** `src/palacio/cognicao/consumo_auto.py`.

- `FonteSqlite`: leitor SOMENTE LEITURA da tabela `ai_calls` (abre com `mode=ro` e `query_only`; testado que o arquivo não muda e que `DELETE` falha).
- `FonteLivroJsonl`: leitor somente leitura do livro encadeado do `pago_t` (linha parcial ou cadeia quebrada = indeterminado).
- `GuardaAuto(Guarda)`: dentro da trava exclusiva de cada reserva relê a fonte e sobrescreve o consumo informado (valor digitado é ignorado). Soma produção + avaliação contra US$ 0,50/dia e US$ 5,00/mês; construir com teto maior levanta `ValueError`. Linhas `reservada` contam pelo custo reservado (máximo).
- `consumo_atual(fonte)`: consulta sem reservar, para painéis; devolve o consumo ou o motivo do bloqueio.

**Falha fechada** (`ConsumoIndeterminado`, subclasse de `LimiteExcedido`, então `executar` para com `parou_por` explícito e não chama o transporte): fonte ausente; arquivo ilegível; esquema inesperado; linha corrompida (custo não numérico/negativo/infinito, `day` divergente de `at`, data ilegível) - a leitura inteira é invalidada, nunca se "ignora" a linha; leitura obsoleta (> 300 s); consumo registrado no futuro; relógio que volta (marca persistida sob a trava, vale entre processos); tabela truncada (id máximo regride); dia informado diferente do dia UTC do relógio; qualquer exceção inesperada da fonte (a mensagem não vaza o conteúdo da exceção).

**Testes (28, `tests/test_m6_orcamento.py`)** incluem: virada 23:59:59 para 00:00:00, virada de mês e de ano, relógio com fuso -03:00; 6 processos reais (`spawn`, barreira) disputando o último saldo: exatamente 3 reservas de 0,03 passam e a soma nunca ultrapassa o teto; `kill` (`os._exit(137)`) logo após reservar: na retomada a reserva continua contando o máximo; `kill` no meio da gravação da reserva: linha parcial isolada em `.incompleta`, nada apagado; retomada via `executar` não repete chamadas.

## 2. Missão 4 - coletor prospectivo

`pr_coletor.py`, `pr_avaliador.py`, o protocolo e os dados reservados **não foram alterados** (hashes idênticos aos de 2026-12-21, testado). Toda a lógica nova está em módulos novos em `research/homologacao/prospectivo/`:

| Requisito | Onde | Como |
|---|---|---|
| Trava contra execuções simultâneas | `pr_trava.trava_exclusiva` | trava do SO não bloqueante (cai sozinha se o dono morrer) + arquivo `coletor.dono`; dono morto detectado (`dono_anterior_morto`); nada de dado é apagado |
| Integridade dos registros | `pr_integridade.verificar_integridade` | cadeia completa, continuidade, duplicatas, linha parcial, âncora; não levanta, devolve relatório |
| Ponto de referência independente | `pr_integridade` (`ancora.jsonl` em OUTRA pasta) | cadeia própria `{n, head, prev, hash}` gravada após cada lote; detecta truncamento mesmo com cadeia de dados válida e regravação total com cadeia refeita; `exportar_ancora` gera só `n` e hashes (sem dado de mercado) para registro externo (commit/tag) e `conferir_exportada` detecta o caso "apagar dados e âncora juntos" |
| Anti-duplicação | `pr_coletor` + varredura própria | mesmo candle com mesmo valor é idempotente; com valor diferente é `ErroAdulteracao`; duplicata no arquivo é reportada |
| Recuperação | `pr_integridade.recuperar` | registro de intenção antes de gravar; se morrer antes da âncora, o lote não confirmado vai para `incompletas.bin` (quarentena) e o arquivo volta ao último ponto íntegro (tudo-ou-nada); linha parcial isolada à parte; arquivo menor que o da execução interrompida = erro sem alterar nada |
| Bloqueio na VPS | `pr_trava.verificar_ambiente` | exige `PALACIO_COLETOR_AUTORIZADO=1`; recusa `PALACIO_AMBIENTE` de produção, variáveis do serviço (`PALACIO_API_TOKEN`, `PALACIO_WORKER`, ...), marcadores no disco (`/opt/palacio-quant-ai`, `/.dockerenv`) e nome de máquina de servidor; hostname/disco indeterminado = recusa; mensagens nunca trazem IP nem nome |
| Bloqueio de execução agendada | `pr_trava.verificar_nao_agendado` + `confirmar` | recusa `INVOCATION_ID`, `JOURNAL_STREAM`, `CRON`, `CI`, `GITHUB_ACTIONS`, Kubernetes etc.; exige stdin e stdout em terminal; confirmação digitada `CONFIRMO <código aleatório>`: `echo CONFIRMO \|` é recusado (testado também em processo real) |

Entrada sancionada: `pr_coletor_seguro.py` (`coletar_seguro`, `main`). **Decisão deliberada sobre o hash congelado:** `pr_coletor.py` não foi tocado; em `pr_spec.py` só foram ACRESCENTADOS os hashes dos três módulos novos ao bloco `HASHES_CODIGO_CONGELADO` (mudança só de robustez, sem parâmetros, estatística ou protocolo). `test_prospectivo` e `test_m5` continuam verdes.

**Testes (`tests/test_m6_coletor.py`, 45):** concorrência real (5 processos com barreira: cada candle entra exatamente uma vez); `kill` no meio da gravação (4 linhas completas + meia linha) e `kill` depois de gravar e antes da âncora: retomada sem perder nem duplicar, prefixo íntegro preservado byte a byte, quarentena preenchida; truncamento e regravação total detectados pela âncora (a cadeia de dados sozinha NÃO os detecta - o teste mostra isso); dado anterior a 2026-12-16 continua recusado e nada é gravado.

## 3. Resultados
- `test_m6_orcamento.py` 28 passed; `test_m6_coletor.py` 45 passed; `test_prospectivo.py`, `test_m5.py`, `test_auditoria_final.py`, `test_m2_orcamento.py`, `test_fase24t_pago.py` verdes (suíte completa NÃO foi executada, por memória; só os arquivos pertinentes).

## 4. O que NÃO foi verificado / limites
- PostgreSQL real: a fonte de produção foi testada só com SQLite temporário; contra Postgres exige um leitor com papel somente leitura (não implementado, não testado).
- Provedor real/cobrança real: nenhuma chamada paga; o consumo REAL cobrado pelo provedor (fatura) não é consultado, só o que a produção registra em `ai_calls`. Gasto feito fora do gateway não aparece.
- `GuardaAuto` ainda não está ligada aos executáveis existentes (`rodar_pago_t.py`, `coletar_ae.py`): continuam com valores manuais até alguém trocar a construção da Guarda (mudança propositalmente não feita nesta missão).
- Âncora: quem controla a máquina pode apagar dados + âncora juntos; só o registro externo (`exportar_ancora` commitado) fecha isso, e ele precisa ser feito/commitado pelo operador.
- `pr_coletor.main` (legado, usado pelos testes oficiais) continua existindo sem as novas travas; o bloqueio vale para quem usa `pr_coletor_seguro`. Fechar o legado exigiria alterar o código congelado e os testes oficiais.
- Detecção de VPS é heurística (variáveis, marcadores, nome); falha fechada por exigir autorização explícita, mas não é prova criptográfica. Trava de SO não cobre sistemas de arquivos de rede sem suporte a lock.
- Windows e Linux: testes executados apenas no Windows desta máquina; o ramo `fcntl` não foi exercitado aqui.
