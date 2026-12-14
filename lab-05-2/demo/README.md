# Ambiente de demonstração — Quant Research Lab, Fase 05.2 (W5)

Data: 13/12/2026. Trabalhador W5 — Quant Research Lab, Palácio Quant AI.
Usuário: Isaac Ariel (Palácio Digital, GitHub `zaacariel222`).

## DEMONSTRAÇÃO — DADOS SINTÉTICOS, NÃO É RESULTADO DE MERCADO

Ambiente de demonstração **separado do backend oficial**: não importa nada de `src/palacio`, não lê o repositório, não usa dados do repositório, não simula conexão com a Binance ao vivo, não opera, não usa dinheiro real. Python puro (stdlib), sem rede, sem credenciais.

## O que mostra

Sobre dados sintéticos determinísticos (seed fixa 42, passeio aleatório geométrico, 252 períodos):

1. **A Quant Arena** — 3 estratégias sobre a mesma série sintética: `buy_and_hold`, `sma_crossover_10_30`, `wait_only`, com custos de 0,1% de taxa + 0,05% de slippage por operação (os mesmos custos da arena da Fase 05). Saída desta demonstração (seed 42): buy-and-hold +62,37% (1 trade), SMA10/30 +28,67% (10 trades), wait_only 0,00% (0 trades). **Isto é um artefato do drift da série sintética, não um resultado de mercado** — a conclusão da Fase 05 mantém-se: nenhuma estratégia demonstrou vantagem estatística; o JUDGE declara "sem vencedor".
2. **Os 8 especialistas** — SHERLOCK, DARWIN, ARGUS, TEMPEST, REGIME, VALIDATOR, COST, JUDGE: papéis e veredictos sintéticos sobre o mesmo experimento (ex.: REGIME classifica o regime sintético; COST calcula o custo de ida-e-volta sintético de 0,30% por operação; VALIDATOR declara a amostra insuficiente para afirmar vantagem).
3. **O diagnóstico WAIT** — contagem de decisões WAIT sintéticas por motivo, com regras que espelham a lógica descrita na Fase 05 (sem usar o código do backend): nesta demonstração, 135 WAIT em 222 períodos (60,8%) — 86 por "volume abaixo da média", 49 por "sem tendência (SMA10 <= SMA30)".

## Rótulos

Toda a saída carrega o rótulo explícito **"DEMONSTRAÇÃO — DADOS SINTÉTICOS, NÃO É RESULTADO DE MERCADO"** — no cabeçalho e no rodapé do texto, no dicionário devolvido por `run_demo()` (`label` e `disclaimer`), em cada veredicto de especialista (`note`) e no diagnóstico WAIT (`note`). Os testes verificam que o rótulo está em toda a saída.

## Como correr

```bash
cd lab/demo
python3 demo.py            # mostra a demonstração
python3 -m unittest -v     # 7 testes, todos passaram (13/12/2026, OK, 0,008 s)
```

## Arquivos

| Arquivo | Papel |
|---|---|
| `demo.py` | Demonstração completa: gerador sintético, arena, especialistas, WAIT, texto rotulado. |
| `test_demo.py` | 7 testes (determinismo, rótulo em toda a saída, 3 estratégias, 8 especialistas, soma do WAIT). |
| `README.md` | Este documento. |

## Limites (não verificado / não feito)

- Nenhum número aqui é resultado de mercado, rentabilidade, previsão ou recomendação.
- A demonstração não se liga à Binance, não lê dados reais e não valida nenhuma estratégia — para validação, ver a Quant Arena da Fase 05 com dados fora da amostra.
- Os veredictos dos especialistas são ilustrativos (texto fixo + 2 métricas sintéticas), não implementações dos especialistas — as implementações ficam nas frentes próprias da Fase 05.2 (`lab/specialists/`).
