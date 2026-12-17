# Quant Lab V4 — Etapa 1: Auditoria econômica

> **Os dados já foram examinados** (2019-01-01 a 2026-12-16, diário, 713 pares USDT, universo pontual). Esta auditoria é **diagnóstico**, não confirmação. Os valores de p **não** estão corrigidos para as cerca de 130 configurações já testadas nas fases V2, 24-G, V3 e V4.
> Reprodução: `python auditoria_economica.py PASTA_1D PASTA_4H ESCOLHAS_V3.json SAIDA.json` (5 testes em `test_auditoria_economica.py`). Saída completa em `AUDITORIA_V4.json`. A execução foi na VPS, em contêiner sem rede, com os dados do V3 montados só para leitura e saída em armazenamento próprio do V4.

## Método
O retorno diário de cada estratégia, decidido no fechamento e executado na abertura seguinte, foi separado em três partes que somam exatamente o total (identidade testada):
- **mercado:** exposição média × retorno médio do universo (top-30 líquidos elegíveis);
- **momento (timing):** exposição acima ou abaixo da média × retorno do universo;
- **seleção:** Σ peso × (retorno do ativo − retorno do universo).

Os **custos** são a diferença entre a simulação bruta e a líquida, com taxa de 0,15% e deslizamento de 0,05% por lado. A **vantagem** é testada com bootstrap circular em blocos de 20 dias. As porcentagens "% a.a." são médias aritméticas anualizadas e não incluem o efeito da volatilidade sobre o retorno composto (veja a constatação 1).

## Resultado por estratégia (V3, parâmetros congelados)
| | H1 rotação | H2 momentum | H3 tendência | H4 tend. + 4 h | H5 combinação | H6 vol-alvo | Universo top-30 |
|---|---|---|---|---|---|---|---|
| Retorno líquido 2019–26 | +61% | +478% | +313% | +352% | +387% | +117% | **−88%** |
| Retorno bruto (sem custos) | +121% | +856% | +516% | +623% | +614% | +150% | −85% |
| Custo (pp de CAGR por ano) | 4,3 | 8,1 | 6,2 | 7,3 | 6,0 | 2,0 | 2,1 |
| Giro anual (× capital) | 21× | 29× | 26× | 30× | 25× | 9× | 15× |
| Sharpe líquido | 0,38 | 0,66 | 0,64 | 0,73 | 0,65 | 0,69 | 0,08 |
| Queda máxima | −78% | −87% | −53% | −48% | −64% | −28% | −99% |
| Exposição média | 37% | 40% | 39% | 29% | 39% | 12% | 90% |
| Mercado (% a.a.) | 6,4 | 6,9 | 6,7 | 5,1 | 6,7 | 2,1 | 15,5 |
| Momento (% a.a.) / p | 16,5 / 0,12 | 38,2 / **0,005** | 9,1 / 0,17 | 6,9 / 0,22 | 21,2 / 0,03 | 8,1 / 0,02 | — |
| Seleção (% a.a.) / p | −0,2 / 0,54 | 8,5 / 0,32 | 16,3 / **0,002** | 19,5 / **0,0005** | 8,2 / 0,11 | 2,3 / 0,15 | — |
| Correlação média entre mantidos (60 d) | 0,46 | 0,40 | 0,41 | 0,43 | 0,42 | 0,42 | 0,52 |
| Nº efetivo de posições | 18,8 | 3,0 | 7,1 | 5,6 | 7,0 | 7,0 | 27,0 |

## Constatações por causa (o que a diretiva pediu para separar)
1. **Seleção de ativos e dependência de condições de mercado foram as causas dominantes.** O universo de altcoins líquidas teve média diária positiva (+8% a.a. aritmético), mas **−88% composto**. A volatilidade e as quedas de 2022, 2025 e 2026 destroem o capital de quem fica exposto. As famílias do V2 tinham exposição de 94% a 97% (24-F) e herdaram essa perda: os retornos **brutos** já eram de −45% a −99%.
2. **Na maior parte dos casos, não há vantagem estatística na escolha de ativos.** A H1 não tem seleção (−0,2% a.a., p = 0,54) e a H2 também não (p = 0,32). O V2 não tinha vantagem nem antes dos custos (24-F).
   - **A exceção é a regra de tendência com peso inverso à volatilidade (H3 e H4).** A seleção contribuiu +16% a +19% a.a. (p de 0,002 e 0,0005, sem correção), e foi positiva **em todos os 8 anos na H4** e em 7 de 8 na H3.
   - **É o único sinal que vale levar adiante, mas com cautela.** O parâmetro M = 50 foi escolhido nesses mesmos dados, e o p cairia muito com a correção para cerca de 130 tentativas.
3. **Exposição excessiva em condições ruins.** Com amplitude < 50% (1740 dos 2904 dias), o componente de mercado custou cerca de −12% a.a. em todas as estratégias.
   - Nessas condições, a H3 e a H4 ficaram perto de zero no total (+0,7% e +1,9% a.a.). Todo o resultado positivo veio dos dias de amplitude ≥ 50%.
   - O timing de exposição ajudou na H2, H5 e H6 (p de 0,005 a 0,03, sem correção), mas variou muito de ano para ano (H1: +47% em 2023 e −30% em 2025).
4. **Correlação entre ativos.** A correlação média de 60 dias entre os ativos mantidos ficou entre 0,40 e 0,46; no universo, 0,52.
   - A H4, com 5,6 posições efetivas e correlação de 0,43, equivale a apenas cerca de **1,9 apostas independentes**. A diversificação entre altcoins é pequena exatamente quando mais importa (nas quedas, a correlação sobe).
5. **Custos operacionais e giro.** O giro foi de 21× a 30× o capital por ano.
   - Os custos consumiram de 4 a 8 pontos de CAGR por ano, cerca de **metade do ganho bruto** da H1 e entre 35% e 45% do ganho bruto da H2 à H5.
   - A H6 gira 9× e perde só 2 pp. Reduzir o giro é a alavanca mais barata.
6. **Baixa liquidez.** No V3, o ganho de seleção veio da faixa 11–20 do ranking de liquidez, e não da 1–10.
   - A faixa 21–30 foi negativa na H2 e na H5.
   - No V2, a pior faixa de liquidez concentrou parte das perdas (24-F).
   - Com capital pequeno o impacto de mercado é desprezível, mas a liquidez se comporta como **fator de risco**: os menos líquidos caem mais nas quedas amplas.
7. **Dependência de condições específicas.** A H1, H2 e H5 perderam em 2022, e a H1, H3, H4 e H5 em 2025. Nenhuma estratégia teve retorno total positivo em todos os anos.
   - A queda máxima de todas, exceto a H6 (−28%), ficou bem acima do limite de 25%.

## Conclusão da Etapa 1
- **A perda vem principalmente de ficar exposto a altcoins nas quedas amplas.** Somam-se a isso custos de giro altos e diversificação ilusória (correlação alta).
- **A única vantagem de seleção com aparência de robustez é tendência com peso inverso à volatilidade entre os 20 mais líquidos.** Ela foi encontrada em dados já examinados e precisa de confirmação independente.
- **Implicações para o V4:**
  - permanecer em caixa fora de regimes favoráveis;
  - girar muito menos;
  - limitar risco pela correlação, e não só pela contagem de ativos;
  - medir tudo contra BTC e contra o caixa, não só contra um índice de altcoins.
- **Nada disso demonstra rentabilidade.**

## Etapa 6 (custos operacionais medidos em 17/12/2026, só leitura)
- **IA:**
  - teste oficial: US$ 0,051 em 16/12 e US$ 0,085 em 17/12 até as 10 h;
  - dezembro até agora: US$ 0,59 (155 chamadas, incluindo US$ 0,45 de 15/12, antes do teste);
  - os 3 agentes Sonnet (CHALLENGER, MAGNUS, STRATEGIST) respondem por cerca de 80% do custo desde 16/12;
  - a 24-E mostrou que nenhum agente de IA mudou uma decisão. A substituição por cálculo determinístico fica proposta para **depois** do teste oficial, com autorização.
- **Reuniões e ordens:** 70 reuniões registradas entre 16/12 00:00 e 17/12 10:00; 0 ordens.
- **VPS:**
  - R$ 108,99 por mês (24-E); carga média de 0,2 a 0,5;
  - os contêineres de produção usam cerca de 0,9 GB de RAM; o Ollama fica parado com 278 MB;
  - disco: 25 de 96 GB.
- **Armazenamento:**
  - imagens Docker: 8,5 GB; cache de build: 10,7 GB (recuperável, mas não removido sem autorização); volumes: 2,0 GB;
  - pesquisa da Fase 24: 1,3 GB.
- **Pesquisa:** a auditoria rodou em poucos minutos na própria VPS, sem custo extra.
