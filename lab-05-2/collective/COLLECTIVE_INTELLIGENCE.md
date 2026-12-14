# Inteligência coletiva — Scorecard experimental — Quant Research Lab, Fase 05.2 (P07)

Data: 13/12/2026. Trabalhador W2.
Base: `LOSS_INVESTIGATION.md` §6.2–§6.4 (qualidade e independência das
evidências, contradições), H11 (ausência de vantagem estatística),
H20 (indicadores redundantes), H24 (agentes que prejudicam decisões),
`AGENT_AUDIT.md` §5.3 (protocolo de ablação).

## O problema

O sistema oficial não pondera agentes por desempenho passado: o MAGNUS
recebe todos os relatórios com o mesmo estatuto, e o `scorecard` existe
para medir acerto por agente mas — por leitura estática — não alimenta
nenhuma decisão (H24). Ao mesmo tempo, a maioria dos analistas lê os
mesmos candles da Binance: a diversidade aparente de 24 agentes é
diversidade de *transformações*, não de *fontes* (H20, §6.3).

Este scorecard mede o coletivo — não o agente isolado — e fá-lo com
controle explícito de amostra e incerteza.

## Módulo (`lab/collective/scorecard.py`)

| Função | O que mede |
|---|---|
| `accuracy_by_regime(records)` | Precisão por regime, com IC 95% bootstrap e suficiência de amostra |
| `inconsistency(signals)` | Taxa de desacordo entre pares de agentes e taxa de decisões sem consenso |
| `correlation_between_agents(signals)` | Correlação de Pearson entre sinais; pares com \|r\| > 0,9 sinalizados como redundantes |
| `cost_per_agent(records)` | Custo total e por sinal, por agente |
| `independent_evidence(records)` | Nº de fontes distintas por sinal; fração de sinais com ≤ 1 fonte |
| `required_sample_size(p, delta)` | N necessário para detectar uma vantagem (proporção) |
| `required_sample_size_mean(sigma, delta)` | N necessário para detectar um retorno médio |
| `bootstrap_ci(values)` | IC da média por bootstrap (seed fixa, determinístico) |
| `build_scorecard(records, signals)` | Scorecard completo: tudo acima + retorno médio por agente com IC |

## A regra dos 30: NÃO são automaticamente suficientes

O sistema oficial exige 30 sinais julgados para "conclusivo"
(`evaluation.py`, `MIN_SAMPLES = 30`). Este scorecard **não aceita
esse número como suficiente por defeito**: o tamanho necessário é
calculado para o efeito que se quer detectar.

- Detectar uma vantagem de **5 pontos percentuais** na acurácia
  (poder 80%): **n = 784** — não 30.
- Detectar um retorno médio de 1% com σ = 2%: **n = 32**.
- Detectar um retorno médio de 1% com σ = 10%: **n = 784**.

Cada métrica reporta `sufficient` (n >= necessário) e, quando n é
insuficiente, a conclusão é **"inconclusivo por falta de amostra"** —
nunca "sem edge" nem "com edge". Não ter provado edge não é provar que
não há edge (H11).

## Guarda — agentes não alteram permissões/limites

Este módulo é **somente leitura e cálculo**. Não existe aqui nenhuma
função que escreva, altere ou proponha alteração de limites de risco,
permissões, configurações ou do sistema oficial. O scorecard produz
recomendações; qualquer mudança exige revisão humana e aprovação do
proprietário (LOSS_INVESTIGATION.md §7.8).

A guarda é verificada por teste: `test_sem_funcao_de_escrita_de_limites`
inspeciona o código-fonte de `scorecard.py` e falha se encontrar nomes
como `set_limit`, `write_limit`, `update_limit` ou referências a
`risk_limits` / `PALACIO_AI_MAX_DAILY_USD`, e confirma que as únicas
funções definidas são as de leitura/cálculo listadas acima.

## Testes

```bash
cd lab/collective && python3 -m unittest test_collective -v
```

**Resultado real (13/12/2026): 25 testes, OK, 0,42 s.**
Inclui: n=784 para 5 p.p. (e > 30), determinismo do bootstrap, IC que
contém a média, insuficiência com n=30, correlação 1,0 de séries
idênticas e −1,0 de séries opostas, evidência de fonte única e a
guarda de não-escrita de limites.

## Evidências — demonstração (dados sintéticos)

30 sinais do TREND em regime lateral, acurácia 50% (15/30):

- Precisão lateral: 0,50, IC 95% [0,30; 0,70], n necessário 784 →
  `sufficient: false`, conclusão **"inconclusivo por falta de amostra"**.
- Inconsistência (TREND × VISION, 40 decisões): desacordo entre pares
  0,50; decisões sem consenso 0,50.
- Correlação TREND × VISION: 0,6364 — abaixo do limiar de redundância
  (0,9); nenhum par redundante.
- N necessário para delta de 5 p.p.: 784.

Nada disto é resultado do sistema oficial: é a demonstração do método
sobre dados sintéticos.

## Pendências

- Alimentar o scorecard com sinais julgados reais (atas + fills) e com
  a classificação de regime do REGIME (29) — hoje os registros são
  fornecidos pelo chamador.
- Usar o scorecard como entrada do JUDGE (32) para ponderar agentes
  por desempenho passado (H24) — ligação ainda manual.
- A ablação completa (AGENT_AUDIT.md §5.3) continua por executar em
  dados reais; o scorecard mede, não executa a ablação.
