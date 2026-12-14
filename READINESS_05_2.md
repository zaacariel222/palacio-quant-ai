# RELATÓRIO DE PRONTIDÃO — FASE 05.2 — Palácio Quant AI

> **Nota de publicação (13/12/2026 23:34 -03, decisão do proprietário):**
> a Fase 05.2 é publicada na branch `muse/quant-research-lab` na pasta
> `lab-05-2/`, incluindo os 25 CSVs brutos da Binance, o manifesto com
> origem (`lab-05-2/data/datasets/manifest.json`), os hashes
> (`lab-05-2/data/DATASETS_SHA256.txt`) e o comando de reprodução
> (`lab-05-2/README.md`). Isso preserva o `lab/` paralelo do commit
> c3bd80c, que avançou a branch além do head 7dfdd3e citado abaixo.
> Referências a `lab/` neste relatório correspondem a `lab-05-2/`.

Data: 13/12/2026. Coordenação: Muse (coordenador da Fase 05.2).
Usuário: Isaac Ariel, proprietário da Palácio Digital, GitHub `zaacariel222`.
Backend: `zaacariel222/palacio-quant-ai`, `main` b1ca974.
Branch de pesquisa: `muse/quant-research-lab`, head verificado 7dfdd3e (6 commits da Fase 05 preservados: 8503666, 366aca4, 9d2c2e2, 96c8d40, b216afa, 7dfdd3e).
Todo o trabalho da Fase 05.2 está em staging em `~/workspace/quant-research-lab/lab/` — **nenhum push foi feito por esta fase**; o push fica para o agente principal, via API.
Frontend: `zaacariel222/palacio-quant-ai-9174984f` — 404 na API, não verificado. `claude/escritorio-3d-v2` não aparece na lista de branches.

## 0. Verificação do coordenador (não apenas relato dos trabalhadores)

Re-executei todos os testes do código novo em 13/12/2026, em disco, com o comando
`python3 -m unittest discover -p "test_*.py"` em cada diretório:

| Diretório | Testes | Resultado |
|---|---|---|
| `lab/specialists` | 54 | OK |
| `lab/wait` | 19 | OK |
| `lab/collective` | 25 | OK |
| `lab/costs` | 14 | OK |
| `lab/data` | 10 | OK (fixture local, sem rede) |
| `lab/validation` | 17 | OK |
| `lab/coverage` | 7 | OK |
| `lab/continuous` | 10 | OK |
| `lab/memory` | 10 | OK |
| `lab/demo` | 7 | OK |
| `quant-arena` (Fase 05, intacta) | 31 | OK |
| **Total re-verificado** | **204** | **0 falhas** |

Verifiquei ainda: `lab/coverage/engine.py --verify` → `RECONCILIAÇÃO OK`, 100 entradas no ledger;
datasets reais: 25 CSVs + `manifest.json`, 150.000 linhas com cabeçalho = 149.975 candles fechados;
`lab/validation/results_validation.json` presente (320 KB).
Nenhum código do repositório foi executado em nenhuma frente. Nenhum teste do backend foi rodado.

## 1. Avaliação individual por módulo

Estados: FUNCIONAL E TESTADO / IMPLEMENTADO SEM TESTE / PARCIALMENTE IMPLEMENTADO /
SOMENTE DOCUMENTADO / BLOQUEADO / INEXISTENTE.

### P01 — Auditoria completa dos 24 agentes — FUNCIONAL E TESTADO (auditoria; testes de ablação não executados)
- Evidência: `lab/audit/AGENT_MATRIX_05_2.md` (582 linhas). 51 arquivos lidos via API, zero 404s.
- Contagens corrigidas: categorias principais mutuamente exclusivas somam 24 —
  matemática em `ANALYSTS` 9, estatística 4, regras em `ANALYSTS` 3, fallback por regras fora de
  `ANALYSTS` 2, sem função mas com substituto determinístico 2, só YAML + carimbo 4.
  A Fase 05 somava 29 (6+9+4+5+5) por dupla contagem de SUPERVISOR, STRATEGIST, MAGNUS,
  EXECUTOR e AUDITOR. Reconciliação completa no §2.3 da matriz.
- Achados: `cycle.py` reimplementa ATLAS e TREND com fórmulas diferentes das de
  `analysts.py`; sem IA e sem `rules_fallback`, a decisão é sempre WAIT por desenho;
  só 3 sinais chegam à decisão por código (TREND, CHALLENGER, SENTINEL);
  EXECUTOR e AUDITOR são carimbos no `pipeline.py`; memória é write-only para 18 dos 24;
  `research.evaluate()` não é chamada por ninguém nos arquivos lidos;
  fontes públicas desligadas por defeito.
- Discrepância registada pelo coordenador: o trabalhador W1 afirma que a Fase 05 "não tinha lido"
  `pipeline.py`, `broker.py`, `store.py`, `risk/*`, `backtest/*`, `quant/*`, `service.py`,
  `data/*`, `evaluation.py`, `research.py` e `db.py`. Isso conflita com
  `LOSS_INVESTIGATION.md` §1.4, que lista exatamente esses arquivos como lidos na Fase 05.
  O valor da Fase 05.2 aqui é a matriz, a reconciliação e as correções de §1.3 da matriz —
  não a leitura de arquivos novos. Ganho real de cobertura de arquivos: só `schemas.py`
  (ver §8). Os testes de ablação continuam propostos, não executados — análise estática apenas.

### P02 — Oito especialistas funcionais — FUNCIONAL E TESTADO (em laboratório, com dados sintéticos)
- Evidência: `lab/specialists/` — 8 módulos + `registry.py` próprio (25–32 só no laboratório,
  `registry.py` oficial intocado) + `runs.json` + README. 54 testes, OK.
- SHERLOCK, DARWIN, ARGUS, TEMPEST, REGIME, VALIDATOR, COST, JUDGE: entradas/saídas
  estruturadas, `ValueError` em entradas inválidas, histórico experimental registado.
- Demonstração (sintética, seed 123, não é resultado de mercado): SHERLOCK atribui 5 de 6
  perdas; DARWIN encontra o ótimo conhecido SMA 10/30 em 8 gerações; TEMPEST mostra a
  estratégia ingênua de momentum a quebrar o limite de DD 10% em 4 de 5 cenários;
  JUDGE promove TREND (73,75) e propõe fundir VISION (27,75).
- Pendente: validar com dados reais da Binance fora da amostra e com `risk_reasons`/atas reais.

### P03 — Investigação do WAIT — FUNCIONAL E TESTADO (diagnóstico + contrafactual em simulação)
- Evidência: `lab/wait/` — `wait_diagnosis.py` (9 motivos com prioridade + tabulação),
  `counterfactual.py` (só simulação, sem look-ahead, disclaimer em cada resultado),
  `WAIT_DIAGNOSIS.md`. 19 testes, OK.
- Demonstração: 4 casos tabulados → 75% WAIT legítimo, 25% falha operacional.
  Nenhuma proteção foi removida. O contrafactual não prova que a decisão estava errada.

### P04 — Unificação dos custos — FUNCIONAL E TESTADO
- Evidência: `lab/costs/` — `cost_model.py`, `engine_v2.py` (versão do motor da arena,
  arquivos da Fase 05 não editados), `adapter.py`, `COST_MODEL.md`. 14 testes, OK.
- Modelo único: taxa + slippage + metade do spread + impacto de liquidez + custo
  computacional explícito (0 por defeito). Execuções parciais com teto de 1% do volume.
- Reconciliação PnL = variação patrimonial verificada por teste que falha se
  `equity_final − equity_inicial ≠ Σ pnl_net`. Com `CostModel.arena_v1()`, a v2
  reproduz a v1 exatamente (diferença 0,0 em 9 estratégias × 3 períodos).
- Limite: parâmetros de custo são os do sistema auditado, **não calibrados** contra
  execução real; `impact_coeff` (0,01) é de exemplo, não calibração.

### P05 — Dados históricos reais — FUNCIONAL E TESTADO
- Evidência: `lab/data/binance_import.py` (urllib stdlib, sem chave, retry/backoff),
  `DATA_ACQUISITION.md`, 25 datasets em `lab/data/datasets/` + `manifest.json` (22 MB).
- `api.binance.com` devolve **HTTP 451** nesta localização (verificado em api.binance.com
  e api1–api4); usado `data-api.binance.vision` (HTTP 200), mesmo endpoint público,
  domínio de dados que o próprio backend usa. Trocável via `--base-url`.
- **25 datasets, 0 falhas, 150 chamadas, 149.975 candles fechados**
  (BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT × 5m, 15m, 1h, 4h, 1d; 1d até 2021-06-23).
  Validação: 0 gaps, 0 duplicados, 0 rejeitados; 1 candle em formação excluído por dataset;
  nenhum candle futuro. Tudo com `source="real_binance"`.
- Limite: histórico 1d limitado ao teto de 2.000 candles por chamada (ampliável via `--max-candles`).

### P06 — Validação científica avançada — FUNCIONAL E TESTADO
- Evidência: `lab/validation/` — `walk_forward.py`, `monte_carlo.py`, `run_validation.py`,
  `VALIDATION_05_2.md`, `results_validation.json` (320 KB). 17 testes, OK.
- Treino 60% / validação 20% / teste final 20% (reserva inédita, tocada uma só vez);
  walk-forward 4 janelas; Monte Carlo 10.000 cenários (seed fixo, bloco 10);
  bootstrap em blocos (IC 95% + p-valor); sensibilidade ±20–50%; estresse + custos dobrados;
  avaliação por regime; Holm-Bonferroni (9 estratégias).
- **Declaração expressa: NÃO houve vantagem estatística após custos — nem em dados reais
  nem sintéticos.** Holm-Bonferroni: **0 rejeições de H0 em 117 testes**
  (0/90 nos 10 datasets reais + 0/27 nos sintéticos). Nenhum IC 95% exclui zero a favor;
  os únicos ICs que excluem zero são contra a estratégia. Só 5 de 90 células OOS reais
  são positivas (melhor caso: rompimento ETH 1d +21,09%, p=0,276). O caixa (0%) supera
  todas as ativas em 9/10 datasets reais. Monte Carlo: mediana negativa para todas as
  estratégias em todos os datasets reais; fração com prejuízo 59%–88%. Walk-forward:
  nenhuma estratégia positiva na maioria das janelas em todos os datasets; degradação
  treino→teste até +230,75% (tendência SOL 1d). **A arena continua sem vencedor — agora
  também com dados reais.**
- Limites: o teste final real cai num mercado em queda forte (1h ~41 dias, 1d 400 dias) —
  os OOS são condicionais a esse regime; teste sintético curto (n=252, teste final de 51 períodos).

### P07 — Inteligência coletiva — FUNCIONAL E TESTADO (em laboratório)
- Evidência: `lab/collective/` — `scorecard.py`, `COLLECTIVE_INTELLIGENCE.md`. 25 testes, OK.
- Precisão por regime, inconsistência, correlação entre agentes, custos por agente,
  evidências independentes; IC bootstrap e poder estatístico calculados.
- Resultado-chave: detectar 5 p.p. de vantagem exige **n=784, não 30** (poder 80%);
  precisão lateral 50% com n=30 é "inconclusiva por falta de amostra" (IC 95% [0,30; 0,70]).
- Guarda verificada por teste: nenhuma função escreve limites de risco; agentes não
  podem alterar as próprias permissões.
- Pendente: ligar o scorecard como entrada do JUDGE e o REGIME ao contrafactual de WAIT
  (hoje as ligações são manuais).

### P08 — Memória e cobertura integral (Full Coverage Engine) — FUNCIONAL E TESTADO (sobre 100 sintéticos)
- Evidência: `lab/coverage/engine.py`, `test_coverage.py`, `COVERAGE_REPORT.md`,
  `manifest.json`, `ledger.jsonl`, 100 documentos sintéticos inócuos em `fixtures/docs/`.
  7 testes, OK. Re-verificado pelo coordenador: `--verify` → `RECONCILIAÇÃO OK`, 100 entradas.
- Contagem auditável: **100 recebidos, 100 contabilizados, 100 analisados, 100 validados,
  0 com falha, 0 pendentes, 0 duplicados.** Reinício em etapas (40, depois 35, depois o
  restante) sem duplicar nem perder nenhum; execução extra processou 0.
- Âmbito: cobertura comprovada apenas sobre estes 100 sintéticos — não é cobertura do
  repositório nem dos 24 agentes.

### P09 — Infraestrutura contínua — PARCIALMENTE IMPLEMENTADO (exemplo + backup testado; nada implantado)
- Evidência: `lab/infra/` — `docker-compose.yml` de exemplo, `postgres/init.sql`,
  `redis.conf`, `monitoring/prometheus.yml` + `alerts.yml`, `backup/backup.py`,
  `INFRA_05_2.md`. YAML dos 3 ficheiros validado.
- Backup diário de exemplo testado com dados sintéticos locais: 3 backups criados,
  retenção 2 manteve 2, restauro verificou 2 ficheiros, chave errada rejeitada,
  `diff -r` idêntico. Defeito real encontrado e corrigido (retenção ordenava por nome;
  passou a ordenar por `st_mtime_ns`).
- **A cifra XOR é declarada como EXEMPLO, não criptografia de produção** (produção:
  age/GPG/provedor, chave fora do servidor). Nada foi contratado, acessado ou alterado
  em VPS; imagem Docker de exemplo não existe/não foi construída; características exatas
  do KVM 4 não verificadas; Alertmanager por configurar.

### P10 — Funcionamento contínuo — FUNCIONAL E TESTADO (protótipo experimental)
- Evidência: `lab/continuous/worker.py`, `test_continuous.py`, `CONTINUOUS_OPS.md`.
  10 testes, OK. Smoke real: 2 itens enfileirados, 1º ciclo processou 2, 2º ciclo 0
  e ignorou 2 duplicados; avaliação 1h/24h/7d/30d como relatório do ledger.
- Não é operação real de longa duração; concorrência de dois processos não testada.

### Memória permanente — FUNCIONAL E TESTADO (protótipo experimental)
- Evidência: `lab/memory/memory_store.py`, `test_memory.py`, `MEMORY_05_2.md`. 10 testes, OK.
- JSONL por decisão com todos os campos de `LOSS_INVESTIGATION.md` §7.1; busca por
  decisão/regime/ação/símbolo/modo/resultado; anti-lookahead imposto por validação.
- Guarda em código: `request_promotion` recusa **sempre** (`PromotionRefused`); checklist
  de promoção nasce todo `cumprido: False`. Não existe caminho que escreva no sistema oficial.

### Ambiente demonstrativo — FUNCIONAL E TESTADO
- Evidência: `lab/demo/demo.py`, `test_demo.py`, `README.md`. 7 testes, OK.
- Arena + 8 especialistas + WAIT sobre dados sintéticos, com rótulo
  "DEMONSTRAÇÃO — DADOS SINTÉTICOS, NÃO É RESULTADO DE MERCADO" em toda saída,
  verificado por teste. Nenhum dado do repositório, nenhuma simulação de Binance ao vivo.
- Demonstração (seed 42): buy-and-hold +62,37%, SMA10/30 +28,67%, caixa 0,00% —
  artefato do drift sintético; JUDGE declara "sem vencedor", coerente com a Fase 05.

### Cobertura integral dos arquivos — PARCIALMENTE IMPLEMENTADO
- Evidência: `lab/coverage/FILE_COVERAGE_05_2.md` (W5): árvore completa via API —
  **110 arquivos, 65 lidos na Fase 05 (59,1%), 45 não lidos**.
- Consolidação do coordenador (Fase 05.2): dos 51 arquivos relidos por W1, apenas
  `src/palacio/schemas.py` era novo em conteúdo — os outros 50 já constavam como lidos
  na Fase 05. **União Fase 05 + 05.2: 66/110 = 60,0%.**
- Maiores buracos restantes: API/autenticação (11 arquivos, incl. `api/app.py`),
  9 de 11 testes do backend, infra + raiz, contratos do escritório 3D.
  9 `__init__.py` vazios (0 bytes) contam no total; a não-leitura deles não esconde lógica.

## 2. Contagens pedidas (resumo)

| Pergunta | Resposta (13/12/2026) |
|---|---|
| Agentes com código funcional | **18** com função em `analysts.py` (16 em `ANALYSTS` + 2 fallbacks ORACLE/PULSE) + **2** com substituto determinístico no pipeline/ciclo (CHALLENGER, MAGNUS) = 20 com alguma implementação; **4** só YAML + carimbo (SUPERVISOR, STRATEGIST, EXECUTOR, AUDITOR) |
| Agentes que participam efetivamente do ciclo | Ciclo mínimo: **4** (ATLAS, TREND, CHALLENGER, MAGNUS-carimbo). Ciclo completo: **22** com IA (18 de campo + 4 do conselho, quando o gateway está conectado) / **20** com fallback por regras / **18** informantes sem IA — ver matriz §4 |
| Agentes com IA conectada (ao vivo, verificado) | **0**. Infraestrutura real existe (5 adaptadores, gateway, rotas para 6 agentes, preços só Claude); conexão exige chave, teto, autorização e preço — tudo fora do repositório |
| Agentes com memória persistente | Funcional só para os **6 de IA** (quando conectados, via gateway); memória é write-only para 18 dos 24; `Store.save_agent()` sem chamador nos arquivos lidos |
| Estratégias avaliadas | **9** na arena, em 13 datasets (10 reais + 3 sintéticos) na Fase 05.2; 9 × 3 períodos sintéticos na Fase 05 |
| Estratégias com vantagem estatística após custos | **0** — Holm-Bonferroni 0/117; nenhum IC 95% exclui zero a favor |
| Módulos da Fase 05.2 | **13 avaliados acima: 11 FUNCIONAL E TESTADO, 2 PARCIALMENTE IMPLEMENTADO, 0 SOMENTE DOCUMENTADO, 0 BLOQUEADO, 0 INEXISTENTE (nenhum módulo pedido ficou sem entrega)** — correção em 13/12/2026: a versão anterior dizia "12 avaliados: 9 FUNCIONAL E TESTADO", o que contradizia os 13 títulos da §1 (P01–P08, P10, memória permanente e ambiente demonstrativo = 11 funcionais; P09 infra e cobertura integral dos arquivos = 2 parciais). |

## 3. Problemas resolvidos nesta fase

1. Contagens da Fase 05 corrigidas (29 → 24, com reconciliação).
2. `pipeline.py` relido integralmente e os dois fluxos diferenciados (mínimo vs. completo).
3. 8 especialistas passaram de desenho a implementação funcional testada.
4. Custos unificados num modelo único com reconciliação testada; v2 reproduz v1 exatamente.
5. Arena passou a usar dados reais da Binance (149.975 candles, validados) — e o resultado
   negativo manteve-se: sem vencedor também com dados reais.
6. Validação avançada implementada: Monte Carlo 10.000 cenários, bootstrap em blocos,
   Holm-Bonferroni, reserva inédita, sensibilidade, estresse, regime.
7. WAIT ganhou diagnóstico classificado e contrafactual em simulação.
8. Scorecard ganhou controle de amostra/poder (n=784, não 30).
9. Full Coverage Engine comprovado em 100 documentos sintéticos com retomada.
10. Backup diário de exemplo testado com restauração; defeito de retenção encontrado e corrigido.

## 4. Problemas que dependem do Claude (backend oficial)

- Medir `risk_reasons` e `scorecard` por regime em execução real (P0 da Fase 05) — exige
  ler fills/atas/equity de um ambiente em execução; fora do escopo estático.
- Ablação real de TREND e dos trios redundantes (retirar um agente por vez e medir).
- Verificar conexão de IA ao vivo (`ai_calls` com `status='ok'`, chaves/tetos/autorização).
- Taxa real de `missing` por agente; chamadores de `research.evaluate()`, `scorecard`,
  `validate()` e `save_agent()` fora dos 51 arquivos; divergência TREND-ciclo × TREND-analista.
- Consolidar os 24 agentes e implementar os 8 especialistas no sistema oficial (só existem
  no laboratório); remover o limite 1–24 de `registry.py` se os especialistas forem promovidos.
- Verificar o frontend quando voltar a estar acessível (404 em 13/12/2026).

## 5. Problemas que dependem da hospedagem

- Implantação real na Hostinger VPS KVM 4 (nada contratado/acessado/alterado).
- Calibrar limites de memória/CPU com medições reais; confirmar características exatas do KVM 4.
- Alertmanager/envio de alertas; gestão de chaves de backup de produção; cifra de produção
  (a XOR do laboratório é só exemplo).
- Operação contínua real de longa duração; concorrência de dois processos no worker.

## 6. Pendências restantes (ordenadas)

1. Push incremental da Fase 05.2 para `muse/quant-research-lab` (agente principal, via API).
2. Medir `risk_reasons` + `scorecard` por regime antes de qualquer mudança no sistema oficial.
3. Ablação real de TREND e trios redundantes; ler `api/app.py` e demais arquivos não lidos (44 restantes).
4. Validar especialistas/WAIT/scorecard com dados reais fora da amostra e atas reais.
5. Ligar scorecard → JUDGE e REGIME → contrafactual de WAIT (hoje manual).
6. Ampliar histórico 1d além de 2.000 candles; calibrar custos contra execução real.
7. Verificar o frontend quando acessível; re-confirmar a integração Lovable.
8. Decidir cifra/backup de produção e implantar na VPS (só com autorização do proprietário).

## 7. Arquivos da Fase 05.2 (staging, sem push)

`lab/audit/AGENT_MATRIX_05_2.md`, `lab/specialists/` (8 módulos + registry + testes + README + runs.json),
`lab/wait/` (diagnóstico + contrafactual + testes + doc), `lab/collective/` (scorecard + testes + doc),
`lab/costs/` (modelo + engine_v2 + adaptador + testes + doc), `lab/data/` (importador + testes +
DATA_ACQUISITION.md + 25 datasets + manifest.json), `lab/validation/` (walk-forward + Monte Carlo +
run_validation.py + testes + VALIDATION_05_2.md + results_validation.json), `lab/coverage/`
(engine + testes + COVERAGE_REPORT.md + FILE_COVERAGE_05_2.md + 100 fixtures),
`lab/infra/` (docker-compose + postgres + redis + monitoramento + backup + INFRA_05_2.md),
`lab/continuous/` (worker + testes + doc), `lab/memory/` (store + testes + doc),
`lab/demo/` (demo + testes + README), `READINESS_05_2.md` (este arquivo).
Total do laboratório: Fase 05 (22 arquivos, 532 KB) + Fase 05.2 (`lab/`, 23 MB, dos quais 22 MB
são os datasets reais da Binance).
