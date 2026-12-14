# MEMORY_05_2 — Memória permanente experimental — Fase 05.2 (W5)

Data: 13/12/2026. Trabalhador W5 — Quant Research Lab, Palácio Quant AI.
Usuário: Isaac Ariel (Palácio Digital, GitHub `zaacariel222`).

> Implementa o desenho de `LOSS_INVESTIGATION.md` §7 (memória experimental). Memória **experimental e permanente em ficheiro** (`memory_store.py`, JSONL, sem banco externo), separada do `Store` oficial: não alimenta o sistema oficial, não altera limites, não promove estratégias. Sem rede, sem credenciais, sem dinheiro real.

## 1. Formato de armazenamento

- Um ficheiro JSONL por mês (proposta do §7.9; o protótipo usa um ficheiro por `MemoryStore`, ex.: `memory-2026-12.jsonl`), um registo por linha, um registo por decisão.
- Sem dados pessoais, sem credenciais, sem chaves. Apenas decisões, preços e métricas.
- O laboratório **não** escreve no `Store` oficial (`palacio.db` / PostgreSQL).

## 2. Registo por decisão (campos)

| Campo | Conteúdo |
|---|---|
| `experiment_id` | UUID do registo experimental (ou dado) |
| `decision_id` | ID da decisão oficial observada (se houver) ou do laboratório |
| `at` | Data/hora da decisão (ISO 8601 UTC) |
| `symbol` / `interval` | Ex.: BTCUSDT / 1h |
| `action` | BUY / SELL / CLOSE / HOLD / WAIT / HALT (validado) |
| `price_decision` / `quantity` | Preço e quantidade decididos |
| `mode` | `ia` / `regras` / `observado` (validado) |
| `model` | Modelo de IA, se aplicável |
| `info_snapshot` | **Informações disponíveis naquele momento** — snapshot congelado (ver §3) |
| `agents_for` / `agents_against` / `agents_absent` | Agentes favoráveis / contrários / ausentes (a ausência é um dado) |
| `risk_approved` / `risk_reasons` | Aprovado? Por que vetos? |
| `fill` | Fill, se executado (preço, taxa, slippage, `realized_pnl`) |
| `market_conditions` | Regime (`alta`/`baixa`/`range`/`desconhecido`, validado), volatilidade (ATR/preço %), volume vs. média de 20, contexto (notícias/evento macro) |
| `outcome` + `outcome_at` | **Resultado posterior**, registado depois, com timestamp próprio (ver §3) |
| `probable_cause` | Hipótese H1–H26, evidência, confiança declarada (com amostra), o que a falsificaria |
| `lessons` | Lição (uma frase), mudança proposta, estado (`proposta` / `em teste` / `validada` / `refutada` / `promovida (com aprovacao)`) |

## 3. Regra anti-lookahead

- O `info_snapshot` é **congelado** no momento da decisão (`record_decision`).
- O resultado posterior só entra por `record_outcome`, noutra secção e com `outcome_at` distinto — e nunca é copiado para o snapshot.
- `record_decision` **rejeita** qualquer registo que já traga resultado (`outcome`/`result`) — testado.
- `record_outcome` **rejeita** um segundo resultado para o mesmo registo: a memória não reescreve o passado.
- Qualquer registo em que o resultado posterior apareça como "informação disponível" é inválido e deve ser marcado como contaminado (a validação automática desse caso — deteção de contaminação por comparação de timestamps — é pendência, ver §6).

## 4. Busca

`MemoryStore.search(decision_id=..., regime=..., action=..., symbol=..., mode=..., with_outcome=...)` — filtros combináveis, devolve os registos na ordem de registo. Exemplos testados: busca por decisão (`dec-sint-002` → 1 registo), por regime (`range` → 2 de 3), por ação, por símbolo, e por presença/ausência de resultado posterior.

## 5. A guarda — nenhuma promoção automática

**Implementada como código, não só como documento** (`memory_store.py::request_promotion`):

- A função **recusa sempre**: levanta `PromotionRefused` e anexa à exceção o registo de recusa (`err.refusal`), com `approved: False`, o motivo (LOSS §7.8), o `experiment_id`, a mudança pedida e o checklist.
- `promotion_checklist()` devolve os 6 critérios cumulativos de LOSS §7.8 (expectativa líquida positiva fora da amostra; ≥ 30 sinais/trades julgados; robustez a walk-forward em mais de um regime; custos incluídos; revisão humana registada; aprovação do proprietário) — **todos `cumprido: False` por defeito**. Nenhum critério pode ser marcado como cumprido por este módulo.
- **Não existe neste módulo nenhum caminho que escreva no sistema oficial**: a função não recebe destino, não abre `config/risk_limits.yaml`, `config/models.yaml`, nem nenhuma branch. A promoção real exige validação independente (por pessoa diferente de quem propôs, ou segundo método), revisão humana e aprovação do proprietário (Isaac Ariel), fora deste código.

## 6. Testes e resultados comprovados (13/12/2026)

- `python3 -m unittest -v` em `lab/memory/`: **10 testes, todos passaram, OK, 0,005 s, exit 0**, só com decisões sintéticas.
- Cobrem: registo sintético e persistência em ficheiro, snapshot congelado após `record_outcome`, rejeição de resultado no registo da decisão, rejeição de resultado duplicado, erro para `experiment_id` desconhecido, validação de ação/modo/regime/snapshot, busca por decisão/regime/ação/símbolo/resultado, persistência entre instâncias, e a guarda (recusa sempre, checklist com 6 critérios todos `False`).
- **Pendências:** deteção automática de contaminação por lookahead (comparar timestamps do snapshot com o resultado); rotação mensal automática do ficheiro JSONL; busca por texto livre nas lições; qualquer registo de decisão **real** observada (não há nenhuma neste protótipo — só sintéticas).
- Nenhum resultado financeiro, nenhuma rentabilidade, nenhuma promoção feita ou proposta para o sistema oficial.
