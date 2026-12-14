# COVERAGE REPORT — Full Coverage Engine (P08) — Fase 05.2

Data: 13/12/2026. Trabalhador W4 — Quant Research Lab, Palácio Quant AI.
Usuário: Isaac Ariel (Palácio Digital, GitHub `zaacariel222`).
Âmbito: apenas documentos sintéticos, seguros e inócuos, criados pelo
laboratório. Nenhum dado real, nenhum conteúdo do repositório, nenhum
código do repositório executado. Código novo, autoral, Python puro stdlib,
sem rede, sem credenciais, sem dinheiro real.

## 1. O que foi construído

| Artefacto | Descrição |
|---|---|
| `engine.py` | Motor de cobertura: manifesto, ledger append-only, retomada, idempotência. |
| `fixtures/docs/doc-001.txt` … `doc-100.txt` | 100 documentos sintéticos gerados pelo laboratório. Cada um contém apenas: `Documento sintético N — conteúdo de teste inócuo` + texto de teste inócuo. |
| `manifest.json` | Manifesto: 100 entradas com `id`, `file`, `hash` (SHA-256), `status`. |
| `ledger.jsonl` | Ledger append-only: 100 linhas, uma por documento, com contador `seq` 1–100. |
| `test_coverage.py` | 7 testes automatizados (unittest, stdlib). |

## 2. Contagem auditável — a soma fecha

Resultado final, verificado por `python3 engine.py --verify`
(`RECONCILIAÇÃO OK`):

| Métrica | Valor |
|---|---|
| Recebidos (total do manifesto) | **100** |
| Contabilizados (analisados + pendentes) | **100** |
| Analisados | **100** |
| Validados | **100** |
| Com falha | **0** |
| Pendentes | **0** |
| Entradas no ledger (`ledger.jsonl`, `wc -l`) | **100** |
| Duplicados ignorados | **0** |
| Reconciliação (`analisados + pendentes == recebidos` e `ledger == analisados`) | **OK — verdadeira** |

Verificação: 100 analisados = 100 validados + 0 com falha;
100 contabilizados = 100 analisados + 0 pendentes = 100 recebidos.
Nenhum documento falhou; por isso não há falha a reportar nesta
execução — a ausência de falhas é o resultado medido, não uma suposição.
O teste de falha existe e está coberto: ver §4, teste de hash divergente.

Como reproduzir a contagem (neste diretório):

```bash
python3 engine.py --verify
wc -l ledger.jsonl          # esperado: 100
python3 -c "import json; m=json.load(open('manifest.json')); print(m['total'], len(m['documents']))"  # esperado: 100 100
```

## 3. Teste de reinicialização durante o processamento (retomada)

Simulação de queda no meio do processamento via `--limit N`
(limite de documentos por execução). Histórico real das execuções,
nesta ordem, em 13/12/2026:

| Execução | Comando | Processados | Pendentes restantes | Ledger após |
|---|---|---|---|---|
| 1 — construção | `python3 engine.py --build-manifest` | 0 (só manifesto) | 100 | 0 |
| 2 — interrupção 1 | `python3 engine.py --run --limit 40` | 40 | 60 | 40 |
| 3 — retomada + interrupção 2 | `python3 engine.py --run --limit 35` | 35 | 25 | 75 |
| 4 — retomada até ao fim | `python3 engine.py --run` | 25 | 0 | 100 |
| 5 — execução extra | `python3 engine.py --run` | 0 | 0 | 100 (sem duplicar) |

Em cada passo intermédio `python3 engine.py --verify` devolveu
`RECONCILIAÇÃO OK` (40/60, depois 75/25, depois 100/0).
Comprovação de retomada sem duplicar e sem perder nenhum:

- 40 + 35 + 25 = 100, exactamente o total do manifesto.
- O ledger tem `seq` 1–100, monotónico, sem repetições de `id`
  (verificado nos testes: `test_ledger_seq_is_monotonic_and_append_only`).
- A execução extra (n.º 5) processou 0 documentos e o ledger
  manteve-se em 100 linhas: nada foi reprocessado.
- O manifesto foi re-sincronizado a partir do ledger em cada
  execução; no fim, os 100 documentos têm `status: validated`.

## 4. Testes automatizados — resultado real

Comando (em `lab/coverage/`):

```bash
python3 -m unittest test_coverage -v
```

Resultado real, 13/12/2026: **7 testes, todos passaram, exit 0.**

| Teste | O que comprova |
|---|---|
| `test_build_manifest_lists_all_with_hash` | Manifesto lista todos os documentos com SHA-256 correcto. |
| `test_full_run_reconciles` | Execução completa: 10/10 validados, soma fecha. |
| `test_resume_after_interruption_no_duplicates_no_loss` | Interrupções com `--limit` (4, depois 3, depois resto): retoma sem duplicar nem perder; execução extra processa 0. |
| `test_ledger_seq_is_monotonic_and_append_only` | `seq` 1..N monotónico; conteúdo anterior do ledger preservado. |
| `test_idempotency_duplicate_ledger_line_ignored` | Linha duplicada no ledger é ignorada (contada como duplicado), não conta duas vezes; a soma continua a fechar. |
| `test_hash_mismatch_is_failed_not_validated` | Ficheiro alterado após o manifesto → `failed`, não `validated` (9 validados + 1 com falha, soma fecha). |
| `test_real_manifest_and_ledger_reconcile_if_present` | Leitura apenas: manifesto real tem 100 documentos com 100 ids únicos. |

Os testes usam diretórios temporários próprios com documentos
sintéticos próprios; não escrevem no manifesto/ledger reais
(excepto o último, que só lê).

## 5. Regras de idempotência e de falha

- Um documento só é `validated` se o SHA-256 do ficheiro conferir
  com o manifesto **e** o marcador sintético esperado
  (`conteúdo de teste inócuo`) estiver presente.
- Hash divergente, marcador ausente ou ficheiro ausente → `failed`,
  com `reason` registado no ledger. Falhas contam como analisadas,
  nunca como validadas.
- O ledger é a fonte da verdade: o manifesto é re-sincronizado a
  partir dele em cada execução; re-ler o ledger é o que permite a
  retomada após reinício.
- Duplicação: um `id` já presente no ledger nunca é reprocessado;
  uma linha duplicada no ficheiro é ignorada e contada em
  `duplicates_ignored`.

## 6. Limites e não verificados

- Cobertura comprovada apenas sobre estes 100 documentos sintéticos.
  Não é cobertura do repositório, dos 24 agentes, nem de qualquer
  sistema oficial — não afirmar isso.
- O motor não lê, não executa e não importa código do repositório.
- Nenhum teste do backend foi rodado por esta frente.
