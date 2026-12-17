# Fase 24-H — Exploração do Lab V3 (dados já examinados: NÃO é evidência)

> 2019-01-01 → 2026-12-16, diário, universo pontual de 713 pares USDT (518 negociando hoje e 195 deslistados; média de 125,8 elegíveis por dia). Custos de 0,15% + 0,05% por lado. Motor `motor_v3` (10 testes). Estes números só servem para **escolher parâmetros** pela regra pré-registrada. A única evidência válida será a confirmação prospectiva, a partir de 2027-01-04.

## Escolhas congeladas (commit 27aecb1, antes da confirmação)
| Hipótese | Parâmetros |
|---|---|
| H1 rotação ativo/caixa | N = 20 mais líquidos, amplitude de 100 dias |
| H2 momentum transversal | K = 3, L = 14 dias (empate com K = 5 em Sharpe mediano de 0,348; desempate pelo menor giro, como pré-registrado) |
| H3 tendência longa com peso por volatilidade | M = 50 dias |
| H4 multitemporal | M = 50 + filtro de 4 h de 120 barras (sem parâmetro livre; avaliação descritiva feita depois do congelamento, sem alterar as escolhas) |
| H5 combinação | H1 + H2 + H3 escolhidas |
| H6 gestão dinâmica de risco | Volatilidade-alvo de 20% ao ano |

## Todas as 24 configurações (nenhuma omitida)
| Config. | Sharpe mediano anual | Retorno 2019–2026 | Queda máxima | Entradas |
|---|---|---|---|---|
| H1 N10 A20 | 0,241 | −16,2% | −88,6% | 1826 |
| H1 N10 A50 | 0,085 | +90,2% | −72,2% | 1110 |
| H1 N10 A100 | 0,152 | +37,2% | −78,5% | 849 |
| H1 N20 A20 | 0,246 | +25,3% | −86,7% | 3320 |
| H1 N20 A50 | 0,271 | +254,3% | −60,9% | 1974 |
| **H1 N20 A100** | **0,302** | +61,4% | −77,7% | 1521 |
| H1 N30 A20 | 0,282 | +17,2% | −85,1% | 4737 |
| H1 N30 A50 | 0,282 | +213,9% | −62,8% | 2766 |
| H1 N30 A100 | 0,256 | +32,2% | −79,9% | 2151 |
| **H2 K3 L14** | **0,348** | +478,0% | −87,4% | 349 |
| H2 K3 L28 | 0,185 | +367,2% | −95,0% | 299 |
| H2 K3 L56 | −0,360 | +19,1% | −97,8% | 234 |
| H2 K5 L14 | 0,348 | +714,7% | −87,1% | 535 |
| H2 K5 L28 | 0,325 | +848,9% | −87,3% | 434 |
| H2 K5 L56 | −0,053 | +230,1% | −92,0% | 363 |
| H2 K10 L14 | 0,286 | +380,1% | −81,6% | 905 |
| H2 K10 L28 | 0,196 | +806,5% | −82,7% | 753 |
| H2 K10 L56 | 0,272 | +473,1% | −78,9% | 622 |
| **H3 M50** | **0,717** | +312,8% | −53,4% | 1665 |
| H3 M100 | 0,424 | +62,3% | −74,1% | 1275 |
| H3 M200 | −0,182 | −53,5% | −86,0% | 987 |
| H4 M50 + filtro 4 h (descritivo; sem parâmetro livre) | 0,875 | +352,2% | −47,5% | 2139 |
| H5 combinação | 0,408 | +386,8% | −64,3% | 1766 |
| **H6 V20** | **0,573** | +117,0% | **−27,9%** | 1766 |
| H6 V30 | 0,535 | +211,9% | −30,7% | 1766 |
| H6 V40 | 0,518 | +202,5% | −35,1% | 1766 |

## Leitura honesta
- **Mesmo na exploração, nenhuma configuração atende ao critério de queda máxima de 25%.** A mais próxima é a H6 V20, com −27,9%. Sem melhora real fora da amostra, a reprovação é o resultado esperado.
- **Os retornos totais são dominados pela alta de 2019–2021.** O Sharpe mediano anual, que é a regra de escolha, é modesto: de 0,3 a 0,7.
- **A gestão dinâmica de risco (H6) foi a única que reduziu a queda para a faixa de −28% a −35%**, ao custo de menos retorno. É coerente com a 24-G: o problema principal é a exposição em quedas amplas.
- **Viés:** a regra de escolha olhou 2019–2026, incluindo os anos de queda que motivaram as hipóteses. Por isso, qualquer número acima é otimista.
- **Nada aqui autoriza operar, promover ou prometer.** A confirmação prospectiva decide.

## Job em sombra (instalado em 17/12/2026, autorizado pelo dono)
- Unidade `palacio-v3-sombra.timer`: roda uma vez por dia, às 00:20 UTC, em contêiner `palacio-pesquisa` (1 CPU, 2,5 GB, usuário 10001), com rede apenas para a API pública de dados de mercado.
- Não tem credenciais, carteira oficial, Testnet nem banco de produção. O código é montado só para leitura.
- Até 03/01 só atualiza candles. A partir de 04/01/2027 refaz H1–H6 e o comprar-e-manter com as escolhas congeladas.
- O registro `registro.jsonl` é encadeado por hash: uma divergência no passado é registrada e nunca reescrita, e a cadeia é verificada a cada execução.
- Para desinstalar: `systemctl disable --now palacio-v3-sombra.timer`.
