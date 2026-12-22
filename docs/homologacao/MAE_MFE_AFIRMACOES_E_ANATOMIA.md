# MAE/MFE: três afirmações restantes, convenções temporais, manifesto dos 76 ZIPs e anatomia das grandes vencedoras

Simulação apenas. Auditor independente. Sem chamada paga, sem dado com dia >= 2026-12-16, sem alterar main, VPS, produção, protocolos congelados ou motor de risco. **Toda a Parte 4 é EXPLORATÓRIA**: as 429 operações já foram examinadas repetidamente; nada aqui é validação nem autoriza mudar regra.
Origem: branch `claude/mae-mfe-vision` (9a38791). Código: `research/homologacao/anatomia/an_*.py` e `research/homologacao/mae_mfe_vision/mv_baixar_e_verificar.py`. Testes: `tests/test_an_afirmacoes.py`, `tests/test_an_manifesto.py`. Dados derivados: `anatomia/an_base.csv` (uma linha por operação, precisão cheia) e `anatomia/an_resultados.json`.
`verificar_429.py` e `recalculado_429.csv` (commit 1ee6d72, origem ChatGPT/gestor, **não** Grok) foram lidos via `git show` como dado não confiável; o script **não foi executado** (a lógica foi relida e reimplementada em `an_convencoes.py`). A conferência abaixo é contra o `recalculado_429.csv` (colunas) e contra meus próprios cálculos a partir dos ZIPs. O CSV original `Palacio_MAE_MFE_429.csv` do gestor continua indisponível.

## 1. Afirmações restantes

| Afirmação (texto do gestor, `RESULTADO_429.md`) | Situação | Definição que reproduz | Meu cálculo (ZIPs) | `recalculado_429.csv` |
|---|---|---|---|---|
| "129 vencedoras sofreram excursão adversa" (de 131) | **Reproduzida, com definição** | MAE estritamente negativa: ao menos uma vela da janela [entrada, saída) com mínima < preço de entrada (sem tolerância). Nenhuma outra variante testada dá 129 | 129/131 | `mae_pct < 0`: 129 |
| "297 perdedoras tiveram máxima acima da entrada" (de 298) | **Reproduzida, com definição** | MFE estritamente positiva: máxima da janela > preço de entrada | 297/298 | `mfe_pct > 0`: 297 |
| 69 / 61 / 168 (soma 298) | **Reproduzida** | Critério pelo teto de preço da janela contra o equilíbrio de custos: 69 = máxima (intrahora) nunca chegou ao equilíbrio; 61 = máxima >= equilíbrio mas nenhum fechamento horário >= equilíbrio; 168 = algum fechamento horário >= equilíbrio | 69 / 61 / 168 | `maxima_liquida_positiva`=0: 69; =1 sem `fechamento_liquido_positivo`: 61; fechamento: 168 |

Detalhes que a frase do gestor não deixa claros:
- **129**: as duas vencedoras restantes (ordem 67 e 86 na lista de 429) têm mínima **exatamente igual** à entrada (MAE = 0,000%), não "sem excursão" por margem. Variantes (vencedoras / perdedoras): MAE < 0 estrito 129 / 298; MAE <= 0 131 / 298; MAE <= -0,01% 126 / 297; MAE <= -1% 27 / 242; algum fechamento horário abaixo da entrada 88 / 295. Ou seja, "excursão adversa" no sentido do gestor é qualquer queda abaixo da entrada, inclusive de 1 centavo; com materialidade de 1% são 27 vencedoras. Inclui a vela de saída (movimento posterior à saída de alvo/stop).
- **297**: a perdedora que falta (ordem 328, entrada 2026-07-13T01:00) tem máxima exatamente igual à entrada. Com `>=`, 298 de 298; com fechamento acima da entrada, 222 de 298 (vencedoras 131/131).
- **69/61/168 não é partição de 297**: soma 298. Os 69 incluem a perdedora de máxima = entrada (68 com máxima acima da entrada + 1). A frase "297 ... Em 69..." sugere 297 = 69+61+168 e isso é falso (297 e 298 diferem em 1).
- Estrito (`>`) ou não (`>=`) no equilíbrio não muda nenhuma das três contagens (testado nas 298; o critério do script do gestor é `>`, o meu `>=`).
- Quebra por motivo: 168 = 149 TREND + 19 stop (líquido -1.127,76); 61 = 47 TREND + 14 stop (-597,70); 69 = 56 TREND + 13 stop (-647,62). A divisão 69/61 **não** corresponde a "saída por stop vs TREND" nem a nenhum critério de saída; é só o teto de preço.
- Conclusão: as três afirmações estão reproduzidas e nenhuma ficou como "não reproduzida". As duas primeiras só sob definição estrita; recomendo o gestor escrever "MAE<0 estrito" e "MFE>0 estrito".
- Testes: `test_afirmacao_129...`, `test_afirmacao_297...`, `test_divisao_69_61_168`, `test_equilibrio_estrito_ou_nao...`.

## 2. Convenções temporais (mm_ x mv_ x gestor)

Exemplo numérico: operação 1 (BTCUSDT, entrada `2025-03-02T09:00`, saída `2025-03-02T17:00`, referência de entrada 85.754,71, equilíbrio 86.012,36). Gerado por `an_convencoes.py`.

| Ponto | mm_ (engenheiro anterior) | mv_ (esta auditoria) | gestor (`verificar_429.py`/CSV) | Exemplo (op. 1) |
|---|---|---|---|---|
| Timestamp de vela | abertura (`open_time`) | abertura | hora Unix inteira da abertura (`ts/3600`) | vela das 11:00 = `[11:00,12:00)`; entrada = hora Unix 483585, saída 483593 |
| Entrada | fechamento da vela que começa em T-1h | idem (429/429 conferido) | idem, **verificado por asserção** (`b[i-1].close == x`) | vela 08:00 fecha 85.754,71 = referência; abertura da 1ª vela da janela é 85.754,72 (0,01 acima: abertura != referência exata) |
| Janela da posição | velas que abrem em [T, S) | idem | `range(i,j)`, idem | 09:00 ... 16:00 (8 velas); a vela das 17:00 é excluída; saída = fechamento da vela das 16:00 = 91.200,00 (429/429) |
| Última vela | incluída; versão `_sem_ult_vela` mantém o **fechamento** dela e exclui só high/low | incluída; `_sem_ult` descarta a vela **inteira** | incluída; não há variante | MFE: janela inteira 7,236%; mv `_sem_ult` 3,403%; mm `_sem_ult_vela` 6,350%; gestor 7,236% |
| Instante do 1º fechamento >= equilíbrio | timestamp do **fechamento** da vela (abertura + 1h) | timestamp da **abertura** da vela | número da vela a partir de 1 (`primeira_hora_positiva`) | vela das 11:00 (3ª vela): mm 12:00, mv 11:00, gestor 3 (diferença de exatamente 1 h entre mm e mv em 297/297) |
| Zero no extremo | `min(lo, entrada)`, `max(hi, entrada)` (clamp) | sem clamp (nenhuma operação teve MAE>0 ou MFE<0, logo equivale) | insere a própria entrada como ponto (equivale a clamp); `hora_min/hora_max` contam de 1, 0 = a entrada | ordens 67 e 86 (mínima = entrada): MAE 0,000 e `hora_min` = 0 no gestor |
| Fechamento acima do equilíbrio | `>=` | `>=` | `>` estrito sobre `p*0,9995*0,999 > x*1,0005*1,001` | sem diferença nos dados (168 nos dois) |
| Fuso | UTC ingênuo | UTC explícito | ingênuo tratado como UTC | idem |
| Janela de dados | só o que as operações cobrem | 76 ZIPs, 34.272 velas, 2025-01-01 a 2026-12-15 | exige contigüidade completa nos 76 | corte exclusivo 2026-12-16T00:00 |
| Timestamp do ZIP | ms | µs (aceita ms) | µs (`divmod(..., 3.6e9)`, exige múltiplo de hora) | `close_time` do ZIP = abertura + 3.599.999.999 µs, não usado |
| Fonte do líquido | registro | recomputado do zero (dif. <= US$ 0,00005) | `(y-x)*q - 4 custos` do registro (tolerância 0,000051) | 30,1986 |

Efeito prático: as diferenças são **de rótulo/convenção, não de dado**; nenhum extremo, contagem ou total muda. Quem cruzar `primeiro_fechamento_acima_custos_ts` do mm com o do mv sem alinhar a convenção verá 1 h de diferença.

## 3. Manifesto reproduzível dos 76 ZIPs

- `mv_manifesto_reproduzivel.json`: por arquivo, URL, par, intervalo (1h), tipo (monthly/daily), data coberta, período coberto, tamanho, sha256 calculado, sha256 do `.CHECKSUM` oficial, velas esperadas, encontradas, duplicadas, fora do período e buracos.
- `mv_baixar_e_verificar.py`: `python -I mv_baixar_e_verificar.py <manifesto> <pasta_zips> [--sem-rede]` (baixa só o que faltar; `--gerar` recria o manifesto). Aceita exclusivamente `https://data.binance.vision`, host exato, sem usuário/porta/query, caminho no padrão spot/klines/1h dos dois pares, e recusa qualquer arquivo cujo dia coberto seja >= 2026-12-16 (inclusive o mensal 2026-12). Falha (exit 1) se: sha256 != `.CHECKSUM` oficial, sha256 ou tamanho != manifesto, arquivo ausente (modo sem rede), buraco, vela duplicada ou fora do período, manifesto fora da lista de 76. Nada do ZIP é executado.
- Resultado real nesta máquina (ZIPs já presentes, nenhum baixado de novo; foram buscados só os 76 `.CHECKSUM`): **76/76 verificados, 34.272/34.272 velas, zero buracos, zero duplicadas**; sha256 idênticos aos de `mv_manifesto_zips.json`.
- Testes com rede mockada (`tests/test_an_manifesto.py`): lista de 76; reutilização sem rebaixar ZIP; modo sem rede; checksum oficial divergente; arquivo adulterado; buraco; 9 URLs proibidas (dia >= 12-16, mensal 2026-12, http, host falso, userinfo, futures, query, par).

## 4. Anatomia das grandes vencedoras (EXPLORATÓRIA)

Base: 131 vencedoras (lucro líquido US$ 1.629,57); total líquido -743,51; total bruto -135,58. "Top-k" = k maiores resultados líquidos. Regras R1/R2/R3 exatamente as de `mv_regras.json` (sha 967c649f..., sem criar nem variar). Bootstrap por bloco: semana ISO da entrada (93 blocos), 10.000 réplicas, semente 20261222, blocos inteiros com reposição; IC percentil 95%. Intervalos de quem mede a dependência temporal; operações sobrepostas dentro da semana ficam juntas.

| | Top 10 | Top 20 | Top 30 |
|---|---:|---:|---:|
| Lucro líquido do grupo (US$) | 346,35 | 655,20 | 943,02 |
| Parcela do lucro das 131 vencedoras | 21,3% (IC 17,3-27,2) | 40,2% (32,7-51,3) | 57,9% (47,5-70,0) |
| Parcela se o lucro fosse uniforme (k/131) | 7,6% | 15,3% | 22,9% |
| Lucro do grupo / |resultado líquido total| (743,51) | 46,6% | 88,1% | 126,8% |
| Lucro do grupo / |resultado bruto total| (135,58) | 255% | 483% | 696% |
| Líquido total sem o grupo (US$) | -1.089,86 (IC -1.665 a -501) | -1.398,71 (-1.961 a -819) | -1.686,53 (-2.201 a -1.118) |
| MAE mediana / pior (antes de vencer) | -0,39% / -2,15% | -0,58% / -2,79% | -0,58% / -2,79% |
| MFE mediana | 7,90% | 7,30% | 7,20% |
| Hora do MFE mediana / duração mediana (h) | 22,5 / 22,5 | 21,5 / 21,5 | 21,5 / 21,5 |
| Saída | 10 alvo | 20 alvo | 30 alvo |
| Interrompidas por R1 (perda de ganho) | 3 (-112,39) | 7 (-238,54) | 13 (-417,31) |
| Interrompidas por R2 | 1 (-35,34) | 2 (-66,71) | 4 (-125,82) |
| Interrompidas por R3 | 10 (-287,11) | 19 (-551,25) | 29 (-809,79) |
| Fecharam abaixo do equilíbrio depois de já terem coberto custos | 3 | 7 | 13 |
| Fecharam abaixo do equilíbrio em alguma hora (inclui antes de cobrir) | 9 | 16 | 26 |
| BTC / ETH | 3 / 7 | 6 / 14 | 8 / 22 |
| Semanas distintas | 9 | 15 | 25 |

Concentração das 131 vencedoras: Gini 0,518; HHI 0,0147 (número efetivo 68 de 131). Bootstrap semanal do total líquido: IC95% -1.335 a -144, P(total > 0) = 0,8%.

Leitura (descritiva, exploratória):
- As vencedoras são moderadamente concentradas (as 10 maiores valem ~2,8x a parcela uniforme), mas o sistema **não depende delas para ser lucrativo**: é negativo com elas; sem elas fica pior (IC totalmente negativo). Elas reduzem o prejuízo, não o eliminam. A pergunta "depende de poucos resultados excepcionais?" tem resposta mista: o lucro bruto das vencedoras sim, o resultado líquido não é positivo em nenhum caso.
- Todas as top-30 saíram por alvo e a maior máxima ocorre na **última vela** em 10/10, 20/20 e 27/30; isso é em parte artefato (a vela de saída de alvo contém o movimento até o alvo, e o MFE inclui essa vela), então "tempo até o MFE = duração" não é evidência de que o ganho aparece tarde.
- MAE antes de vencer é pequena (mediana -0,4% a -0,6%; só uma das 10 maiores passou de -2%): as grandes vencedoras aparecem "limpas" na janela, mas isso é conhecimento retrospectivo.
- R3 interrompe todas as 10 maiores e destrói US$ 287 dos 346; R2 poupa 9 das 10; R1 intermédia. Mesmo achado da auditoria anterior, aqui estratificado por top-k. Não é recomendação de regra.
- **Efeito líquido total (todas as 429, não só top-10):** R2 e R3 somam +121,7 contra o original (R2: IC −78 a +317; R3: IC −319 a +551; ambos contêm zero; os IC do replay são por operação, otimistas, ver `mv_analise.py`). Ou seja, o dano nas top-10 é compensado pelo ganho nas perdedoras; a leitura isolada do dano às grandes vencedoras não deve ser tomada como efeito líquido da regra.
- Fechar abaixo do equilíbrio depois de cobrir custos acontece em 3 das 10 maiores (30%) e 13 das 30 (43%): "devolução temporária" é comum também entre as grandes vencedoras, o que limita qualquer saída de proteção baseada nisso.

### Características observáveis ANTES da entrada (apenas lista; NÃO testadas aqui; investigação pré-registrada em etapa separada)
Já no registro de cada operação (`OPERACOES_24K.json`): `atr_pct` (ATR normalizado), `volatilidade` (categoria), `regime_30d`, `tipo_entrada`, SMA10, SMA30 e ADX (no texto de `motivo_entrada`), ativo, hora e dia da semana UTC da entrada, quantidade/nocional.
Deriváveis dos mesmos ZIPs usando só velas fechadas até a entrada (a construir e pré-registrar): volume relativo, tendência e distância das médias, momentum, correlação BTC/ETH, distância das máximas e mínimas anteriores, relação risco/alvo/custo (exige os parâmetros de stop e alvo vigentes no momento, não gravados no registro).
Proibido como regra ou variável de decisão: MFE, MAE, duração, hora do MFE, motivo de saída e "ser top-k" (todos futuros).

## Não verificado / limites
- Nada do CSV original do gestor foi conferido (indisponível); `verificar_429.py` não foi executado.
- Execução intrabarra, ordem high/low dentro da hora, liquidez, latência, novas entradas, capital liberado e sobreposição entre operações não são modelados.
- Bootstrap semanal assume independência entre semanas; regime de mercado persistente entre semanas não é tratado. Sem correção de múltiplos testes nesta etapa: nenhuma hipótese preditiva foi testada, só descrição e contagens.
- Contagens "excursão adversa" e "máxima acima" dependem de igualdade exata de ponto flutuante (2 vencedoras e 1 perdedora com valores exatamente iguais à entrada); o resultado está de acordo com o CSV do gestor, mas é sensível à definição estrita.
- Resultados exploratórios sobre histórico já examinado: não generalizam; não autorizam mudar stop, alvo ou motor de risco.

## Reproduzir
```
python -I research/homologacao/anatomia/an_rodar.py <pasta_zips> research/fase24/auditoria_24k/OPERACOES_24K.json research/homologacao/anatomia
python -I research/homologacao/anatomia/an_rodar.py --da-base <saida_dir>      # sem ZIPs, a partir de an_base.csv
python -I research/homologacao/anatomia/an_convencoes.py <pasta_zips> research/fase24/auditoria_24k/OPERACOES_24K.json 1
python -I research/homologacao/mae_mfe_vision/mv_baixar_e_verificar.py research/homologacao/mae_mfe_vision/mv_manifesto_reproduzivel.json <pasta_zips>
python -m pytest -p no:cacheprovider tests/test_an_afirmacoes.py tests/test_an_manifesto.py
```
