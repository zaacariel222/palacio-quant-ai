# Especialistas 25–32 — Quant Research Lab, Fase 05.2 (P02)

Data: 13/12/2026. Trabalhador W2. Usuário: Isaac Ariel (Palácio Digital).
Base: `AGENT_AUDIT.md` §6 (desenho dos 8 especialistas), `LOSS_INVESTIGATION.md`
§2 (mapa de decisão) e §7 (memória experimental), `quant-arena/` (arena e custos).

## Regras do laboratório

- Código NOVO e autoral, Python puro (stdlib), sem rede, sem credenciais,
  sem dinheiro real, sem serviços pagos. Não executa código do repositório.
- **Não altera o `registry.py` oficial** (limite 1–24). Os números 25–32
  existem SOMENTE no registro experimental `lab/specialists/registry.py`.
- Nenhum especialista executa ordens reais nem altera limites de risco.
- Nenhum resultado financeiro é inventado: números abaixo vêm da corrida
  de demonstração com dados SINTÉTICOS (seed 123) ou dos testes
  unitários. Nada aqui é resultado de mercado nem do sistema oficial.

## Módulos

| # | Especialista | Módulo | Entrada → Saída |
|---|---|---|---|
| 25 | SHERLOCK | `sherlock.py` | trades simulados → `Investigation` (causa primária + contribuintes + evidências + confiança) |
| 26 | DARWIN | `darwin.py` | genomas + `fitness_fn` + janelas de treino → `EvolutionResult` (melhor candidato, histórico por geração; teste avaliado só no fim) |
| 27 | ARGUS | `argus.py` | candles/quotes → `IntegrityReport` (veredito integra/degradada/inutilizavel, lacunas, duplicados, outliers, cobertura %) |
| 28 | TEMPEST | `tempest.py` | preços + sinais → por cenário (crash, gap, iliquidez, latência, falha de fonte): retorno, drawdown, nº de trades, ponto de quebra |
| 29 | REGIME | `regime.py` | fechamentos → `RegimeClassification` (tendencia_alta/baixa, lateral, volatil, crise) com confiança e transições |
| 30 | VALIDATOR | `validator.py` | candidato + trades de teste + treino/teste → `Verdict` (aprovado/reprovado/aprovado_com_restricoes) com critérios individuais |
| 31 | COST | `cost.py` | valor negociado, tokens de IA → `CostBreakdown` (taxa, slippage, spread, IA, dados; desconhecido declarado, nunca zero) |
| 32 | JUDGE | `judge.py` | registro por agente (ablação, acurácia, custo, missing) → `AgentScore` (0–100, veredito manter/fundir/suspender/promover/excluido/sem_dados) |

Cada módulo: responsabilidade exclusiva, entradas/saídas estruturadas
(documentadas na docstring), `ValueError` em entradas inválidas.
`registry.py`: registro experimental próprio, números 25–32 só no laboratório.

## Testes

```bash
cd lab/specialists && python3 -m unittest test_specialists -v
```

**Resultado real (13/12/2026): 54 testes, OK, 0,084 s.**
Cobertura por módulo: SHERLOCK 8, DARWIN 5, ARGUS 7, TEMPEST 4, REGIME 6,
VALIDATOR 7, COST 7, JUDGE 7, registry 4. Inclui entradas inválidas
(`ValueError`), casos-limite (amostra pequena, custo desconhecido,
conflito de interesses) e determinismo (DARWIN com mesma seed).

## Evidências rastreáveis — corrida de demonstração (dados sintéticos, seed 123)

Série: 120 preços sintéticos (tendência de alta +0,2%/candle até o índice
80, depois −0,4%/candle, ruído gaussiano σ=0,8%). Não é resultado de mercado.

- **REGIME** (janelas de 30): alta (conf. 0,50) → baixa (0,25) → alta
  (0,25) → baixa (0,50); 3 transições. Confianças baixas — coerente com
  janelas curtas e ruído; o classificador declara a incerteza em vez de
  a esconder.
- **ARGUS** sobre os 120 candles: `integra`, cobertura 100%, 0 gaps,
  0 duplicados, 0 outliers.
- **TEMPEST** (sinais ingênuos de momentum, 55 trades): pior cenário
  iliquidez (DD 27,5%); crash 20% → DD 26,4%; gap −10% → DD 17,3%;
  latência 2 barras → DD 11,2%; falha de fonte → DD 3,2%. **4 de 5
  cenários quebram o limite de DD 10%.** Leitura honesta: a estratégia
  de demonstração gira demais (55 trades em 120 candles) e os custos a
  comem — o stress expõe a fragilidade da estratégia, não do módulo.
- **SHERLOCK** (6 trades de demonstração): custo 1, stop_antecipado 1,
  dados 1, regime_inadequado 1, sem_perda 1, desconhecida 1;
  taxa de atribuição 0,80 (4 de 5 perdas com causa).
- **DARWIN** (ótimo conhecido em sma_fast=10, sma_slow=30): melhor de
  treino 0,0 (ótimo exato) em 8 gerações, teste 0,0 — o teste foi
  avaliado só no fim, nunca usado na seleção.
- **VALIDATOR** (candidato de demonstração, 40 trades de teste,
  média +8,125/trade): `aprovado`, todos os critérios passaram.
- **COST**: trade de 10.000 USDT → taxa 20,00 + slippage 10,00 + spread
  2,00 = **32,00 USD**; breakeven 0,32%. Haiku 1M tokens de entrada =
  0,10 USD. Orçamento diário de IA 2,00 USD: gasto 1,50 → 75%, dentro.
- **JUDGE** (demonstração): TREND 73,75 → `promover`; VISION 27,75 →
  `fundir`; PULSE excluído por conflito de interesses (`feeds_judge`).

## Histórico experimental

Ver `runs.json` (neste diretório): cada entrada regista data, comando,
resultado, nº de testes e os números da corrida de demonstração.
Novos experimentos acrescentam entradas — nunca reescrevem o histórico.

## Guardrails

- SHERLOCK: sem evidência suficiente, causa `desconhecida` (nunca inventada).
- DARWIN: seleção só em treino; nenhuma promoção sem VALIDATOR (30).
- ARGUS: sem dados íntegros, recomenda WAIT/HALT; nunca interpola em silêncio.
- TEMPEST: só simulação; travões recomendados vão para revisão humana.
- REGIME: descrição, não previsão; nunca afirma que o regime continua.
- VALIDATOR: não valida o seu próprio trabalho; holdout nunca usado para seleção.
- COST: custo desconhecido é declarado, nunca assumido como zero.
- JUDGE: não julga quem o alimenta; vereditos são recomendações.

## Pendências

- Validar os 8 especialistas com dados reais da Binance Spot fora da
  amostra (trabalho de outra frente; fora do escopo deste trabalhador).
- Integrar o scorecard coletivo (P07) como entrada do JUDGE — hoje o
  JUDGE recebe registros prontos; a ligação é manual.
