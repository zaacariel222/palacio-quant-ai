# Quant Lab V4 — Relatório final e decisão

## Decisão
**REPROVADO. Nenhuma hipótese do V4 apresentou vantagem estatística robusta.** Nenhuma cumpriu os 8 critérios pré-registrados. Nenhuma passou sequer nos critérios 1–3, então os testes de sensibilidade e perturbação não foram necessários (Emenda 1, item 6).
- Pela regra pré-registrada, **nenhuma hipótese vai para confirmação prospectiva** e nada é promovido.
- As escolhas foram congeladas em `ESCOLHAS_V4.json` por transparência, não por aprovação.

> Dados de pesquisa **já examinados** (2019-01-01 a 2026-12-16, 719 pares USDT, universo pontual). Os resultados abaixo são o melhor caso possível: em dados novos, a expectativa é pior. Nada aqui demonstra rentabilidade.

## Resultado fora da amostra (walk-forward ancorado, 2021–2026, já com custos e camada de risco)
| Hipótese | Retorno | Sharpe | Queda máx. | Profit factor | Operações | Exposição média | p bruto | p (Holm) | DSR (N = 130) | Dobras positivas | Critérios ok |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A momentum absoluto/relativo contra BTC | −5,7% | −0,01 | −32,4% | 1,07 | 352 | 9% | 0,49 | 0,99 | 0,04 | 2/6 | 0/8 |
| B tendência com peso inverso à volatilidade | **+74,5%** | **0,76** | **−18,2%** | **1,63** | 763 | 12% | **0,045** | 0,23 | 0,54 | 3/6 | 3/8 |
| C reversão à média em tendência | −2,8% | −0,06 | −16,8% | 0,93 | 264 | 2% | 0,58 | 0,99 | 0,03 | 3/6 | 1/8 |
| D rompimento de volatilidade | +24,1% | 0,47 | −15,1% | 1,40 | 256 | 4% | 0,16 | 0,65 | 0,27 | 3/6 | 3/8 |
| F combinação | +20,8% | 0,29 | −22,1% | 1,17 | 872 | 12% | 0,22 | 0,67 | 0,15 | 3/6 | 2/8 |
| *BTC comprar e manter* | +50,7% | 0,41 | −76,6% | — | — | 100% | | | | | |
| *Cesta dos 20 líquidos* | +68,5% | 0,48 | −83,2% | — | — | 100% | | | | | |
| *Caixa* | 0% | 0 | 0% | | | 0% | | | | | |

Critérios ok: B e D cumprem queda ≤ 25%, profit factor > 1,3 e retorno positivo com custo dobrado. **Nenhuma** tem Sharpe > 1, significância depois de Holm, DSR > 0,95, robustez por dobra (≥ 4/6) ou superioridade estatística sobre o BTC ajustado ao risco (B: p = 0,18).

## Resultados positivos (sem exagero)
1. **A camada de risco funcionou como preservação de capital.** No período inteiro de pesquisa, comparando a mesma configuração com e sem a camada:

   | Configuração | Queda máx. sem → com a camada | Giro anual sem → com a camada |
   |---|---|---|
   | A L30 K3 | −69% → −35% | 177× → 15× |
   | B M50 | −41% → −18% | 56× → 15× |
   | B M100 | −53% → −25% | 36× → 11× |

   O Sharpe se manteve ou subiu na B (0,75 → 0,88). O retorno total caiu, porque a exposição média ficou entre 10% e 14%.
2. **A hipótese B confirma, no walk-forward, a pista da auditoria.**
   - Tendência com peso inverso à volatilidade gerou +74,5% com queda de −18% de 2021 a 2026.
   - No mesmo período, o BTC rendeu +50,7% com queda de −77%. B tem melhor relação risco/retorno descritiva.
   - Ainda assim, a diferença para o BTC ajustado ao risco **não é significativa** (p = 0,18), o p bruto (0,045) não sobrevive à correção, e o Sharpe de 0,76 está abaixo de 1.
3. **Ficar em caixa protegeu nos regimes adversos.** Todas as hipóteses ficaram entre −0,3% e −5% ao ano no regime adverso, contra quedas de 76% a 83% dos benchmarks.

## Resultados negativos
- **A (momentum contra BTC):** sem vantagem (p = 0,49). Ganhou em 2021 e perdeu ou empatou de 2022 a 2026.
- **C (reversão):** acerta 60% das operações, mas perde no total. Os ganhos pequenos não cobrem as perdas e o custo.
- **D (rompimento):** positivo, mas instável (3/6 dobras) e sem significância.
- **F (combinação):** combinar diluiu a B, em vez de diversificar.
- **2025 e 2026 foram negativos para todas as hipóteses**, inclusive a B (−0,6% e −4,8%). O que funcionou de 2019 a 2023 não funcionou nos dois anos mais recentes.

## Evidência reproduzível
- Código:
  - `risco_v4.py` (5 testes);
  - `motor_v4.py` (6 testes, incluindo um que confirma que nenhum sinal usa dados futuros);
  - `validar_v4.py`;
  - `auditoria_economica.py` (5 testes). Total: 16 testes.
- Saída: `RESULTADO_V4.json`, com todas as configurações, dobras, critérios e benchmarks.
- Comando: `python validar_v4.py PASTA_1D SAIDA` dentro do contêiner `palacio-pesquisa`, sem rede (cerca de 30 s na VPS). A execução foi feita duas vezes; a primeira está preservada em `/var/lib/palacio-v4/saida/execucao1`.
- **Alterações depois de ver dados:** só a Emenda 2 (correção da métrica de expectativa e do formato booleano), documentada e sem efeito possível na decisão.

## Limitações
- **Dados já examinados:** a auditoria olhou o mesmo período, e a hipótese B foi desenhada a partir dela. Isso torna o resultado da B otimista.
- **Viés de sobrevivência residual:** pares deslistados antes de 2018 ou fora da lista da Fase 22 ficam de fora.
- **Execução simplificada:** preço de abertura com deslizamento modelado, sem livro de ofertas. O impacto é calibrado para capital de referência de US$ 100 mil.
- **Benchmark ajustado ao risco:** escala constante, sem custos, o que favorece o benchmark.
- **DSR:** a variância dos Sharpes foi estimada só com as 10 configurações do V4.

## Custos operacionais (Etapa 6)
- **Custo do V4:** zero. Todo o V4 roda em Python determinístico, sem chamada de IA, em contêiner limitado na VPS já contratada.
- **Armazenamento do V4:** cerca de 80 MB no total (dados, código e saídas).
- **Custos medidos da operação** (IA, VPS, disco): em `RELATORIO_AUDITORIA_V4.md`.
- **Recomendação, para depois do teste oficial e com autorização:** substituir os 3 agentes Sonnet por cálculo determinístico, porque nenhum agente de IA mudou uma decisão (24-E).

## Próximos passos (não automáticos)
- **O V4 se encerra como reprovado.** O V3 continua sua confirmação prospectiva a partir de 04/01/2027, intacto.
- **Opcional, a decidir pelo dono:** registrar a B apenas como observação descritiva em sombra. Isso **não** a aprova e **não** mudaria a regra: qualquer confirmação futura exigiria novo pré-registro com amostra inédita suficiente.
