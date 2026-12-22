# Revisão adversarial independente das entregas financeiras (simulação apenas)

Revisor independente (não participou da implementação). Base: `origin/claude/operacao-conclusao` @ `86af87d`. Nenhuma branch dos implementadores foi alterada. Sem rede, sem chamada paga, nenhum dado >= 2026-12-16. Scripts de reprodução em `docs/revisao/revfin_scripts/` (usar `python -I`, ZIPs em `vision_zips`, 76 arquivos até 2026-12-15).

## Veredito curto
Nenhuma afirmação numérica central foi invalidada: tudo foi reproduzido do zero. Não há achado CRÍTICO nem ALTO. Há 5 achados MÉDIOS (interpretação estatística e processo) e vários BAIXOS. As conclusões qualitativas ("sem vantagem demonstrada", "A não distinguível do acaso", "D não é achado") continuam corretas, e duas delas ficam MAIS fracas do que o texto sugere no ponto do IC da deriva e do "reprovada" por teste de baixo poder.

## Achados (por severidade)

### MÉDIO
**M1. IC da "deriva/acaso" é falso de tão estreito (AUTOPSIA §0 e §1(1))**
O texto diz "deriva −89,18 (IC95% −96,5; −82,1)". O bootstrap em blocos trata a média incondicional `b24` como constante e só reamostra o nocional. Incluindo a incerteza do próprio baseline (bootstrap em blocos de 7 dias das médias horárias de r24, mesmo universo e mesmo ΣN = US$ 202,7 mil): IC95% = [−398; +249], sd 166. O IC publicado é ~25x estreito e passa a impressão de que "o mercado caiu" é um componente estatisticamente estabelecido; não é distinguível de zero. O ponto central (−89,18) é uma identidade contábil correta (soma dos 3 termos = −135,58, confirmada), só o IC engana. A conclusão "não há vantagem" não muda.
Reprodução: bloco "deriva" em `docs/revisao/revfin_scripts/` (trecho inline abaixo, §Reprodução 7).

**M2. Quebra da saída por motivo condiciona no desfecho (§1(2))**
"Saída por TREND rende −424 contra segurar 24 h; alvo +204 (p 0,0056 e 0,021)". Estratificar por `motivo_saida` condiciona numa variável determinada pelo próprio caminho do preço (alvo = operações que já subiram >= 6%, mecanicamente acima de "segurar 24 h"; TREND = operações em que o sinal virou). O total (−255,9, IC contém zero) é uma contabilidade válida; a divisão por motivo não mede qualidade da regra de saída. O texto já avisa que muda de sinal em h = 72 (confirmado: total passa a +124,9; alvo −131,8), mas ainda redige "a saída por virada de tendência rende menos que segurar 24 h, e o alvo rende mais" como achado. Deveria ser descrita apenas como decomposição contábil.

**M3. "REPROVADA/Nenhuma característica discrimina" a partir de teste de baixo poder (§0, §1(7), §3 H1)**
n = 429 (131 positivas), IC95% do AUC por blocos tem largura ~0,11 (ex.: ADX 0,524 [0,464; 0,586]; ATR 0,520 [0,466; 0,576]). Com Holm sobre 11, só se detectaria AUC >= ~0,60. O pré-registro não declarou efeito mínimo detectável. O correto é "NÃO DEMONSTRADO / sem poder para AUC < ~0,60"; o texto usa "NÃO" (Q9) e "REPROVADA" (H1). Idem "Nenhuma discrimina" no §0. O Q9 formal (critério a do pré-registro) foi aplicado corretamente; o problema é a linguagem de ausência de evidência como evidência de ausência.

**M4. Desvios do pré-registro não declarados, apesar da cláusula "desvios entram numa seção Desvios"**
O documento de resultados não tem seção Desvios. Diferenças que encontrei entre PRE_REGISTRO e código:
 1. Controle G: pré-registro = cada operação com entrada em hora uniforme independente, "sorteios que violam limites são recusados". Código (`op_motor.sorteios_G`) = mesmas durações embaralhadas, posicionadas sem sobreposição por ativo (nunca recusa; `n_recusadas_media` = 0). É um nulo diferente (espaçamentos uniformes ordenados). O §2 descreve o novo desenho, mas não o marca como desvio.
 2. Q6 volatilidade: pré-registro = mediana de v24 em índices e−720..e−1; código = e−721..e−2 (exclui a própria hora e−1). Efeito provavelmente desprezível, mas é desvio.
 3. Q3: o pré-registro exige reportar a rarefação determinística (1 a cada k) e a aleatória. O documento só cita a aleatória. A determinística está no JSON: k=2 −453,51; k=4 **−77,90**; k=8 −47,24 (vs aleatória −374,75/−187,15/−96,75). A dispersão (k=4 determinístico é 10% da perda total, não 25%) contradiz "a perda cai na proporção do giro retirado" no §1(3)/H1.
 4. Cronologia: o pré-registro (3064f8a, 09:17) é anterior no DAG aos resultados (e9c6180, 09:36) e o sha256 confere (`5d2e720b...`; o hash do arquivo checado-out difere só por CRLF do Windows, `git show` bate). Porém o CÓDIGO `op_*.py` entrou no repositório somente no commit dos resultados; nada prova que ele não foi escrito/rodado antes do pré-registro. O próprio pré-registro admite ter visto tabelas por regime/ATR/duração/mês (contaminação de Q6). Não encontrei evidência de resultado alterado após ver dados (rodei de novo: JSON idêntico byte a byte), mas a ordem real execução/pré-registro é INVERIFICÁVEL.

**M5. Correções "B1–B7" da Controladoria têm furos de entrada não finita/zero (fc_metricas)**
O commit diz "entradas não finitas" tratadas, mas (executado de fato, `revfin_scripts/hostil.py`):
 - `psr(x, sr_ref=NaN)` devolve `nan` (número, não NÃO CALCULÁVEL).
 - `dsr(x, n_tentativas=NaN)` devolve `{'dsr': nan, 'sr0_por_periodo': nan}`; `sharpe_maximo_esperado(NaN, v)` = nan.
 - `dsr(x, inf)` e `dsr(x, 10**300)` levantam `StatisticsError` (p fora de (0,1)).
 - `cagr(1, 1e300, 30)` levanta `OverflowError`.
 - **`resumo_serie(eq, periodos_ano=0)` levanta `ZeroDivisionError`** (`dias = (n-1)*365/periodos_ano` sem guarda; `sharpe`, `sortino` e `calmar` têm a guarda, mas o resumo não).
 - `calmar(eq, periodos_ano=1e-300)` devolve 0,0 (CAGR de janela absurda ≈ 0): número sem sentido em vez de NC.
Os casos pedidos que PASSARAM: NaN/inf em séries (NC), série constante (Sharpe/PSR/DSR NC, tolerância relativa), ruína (drawdown −100% marcador RUINA; Sharpe/Sortino/Calmar/Ulcer NC), empates em PBO (rank médio, bate com implementação independente), periodos_ano 0/NaN/inf/negativo em sharpe/sortino/calmar (NC), min_obs < 2 (NC).

### BAIXO
- B-1. Constantes de custo: `fc_constantes.py` diz "uma única definição", mas 0,001/0,0005 são redefinidos em `fc_auditoria_429.py`, `op_motor.py`, `mv_core.py`, `op_autopsia.CUSTO_IDA_VOLTA` e os totais 405,29/202,64 estão digitados (`op_autopsia.Q4`, `fc_auditoria_429.DECLARADO`). Também há texto fixo em `fc_decomposicao` ("18,2%; 54,5%; 27,3%"): números corretos hoje (135,58/743,51 etc. conferem), mas não derivados.
- B-2. A = −7,63% (motor) vs registro −743,51/10.000 = −7,435%: **explicado e confirmado**. O registro dimensiona em média 4,89% do patrimônio realizado (não 5%); escalar cada operação registrada para 5% do patrimônio realizado dá −764,8 vs motor −763,49. O doc diz só "diferença de dimensionamento/arredondamento"; falta esse número. O §0 usa −7,63% para "sistema original" enquanto o resto do projeto cita −743,51 (−7,435%): rotular.
- B-3. A banda de piso de p dos testes: os 22 "discriminam" do Q8 têm todos p de Holm 0,012 = 30 x 0,0004, isto é, o piso do bootstrap com 5.000 réplicas; não há resolução para ordená-los. N = 1 h em Q5 (2 operações) traz IC e p = 0,0005 sem sentido (bootstrap de 2 observações); o doc não cita o p, ok.
- B-4. `mv_analise.py` (replay R1/R2/R3): bootstrap i.i.d. por operação (ignora cluster temporal; BTC/ETH simultâneos), enquanto `an_core` usa blocos semanais. ICs de R1–R3 são otimistas (mesmo assim contêm zero, então a conclusão não muda). A anatomia (MAE_MFE_AFIRMACOES) omite o efeito líquido total de R2/R3 (+121,7), que está em MAE_MFE_VISION.md; leitura isolada do §4 enfatiza só o dano nas top-10.
- B-5. D = "reprodução de H-LF1": o motor comum usa 10% por ativo, 52 operações; a central lista LF1 com retorno 4.629,9 / queda −49,1 (outra janela/exposição). O argumento "H-LF1 já reprovada contra comprar-e-manter de mesma exposição" coexiste, no mesmo parágrafo, com o cálculo linear mostrando que D bate comprar-e-manter de mesma exposição (+12,9% vs −4,4%). A formulação final ("IC contém zero, exploratório") está correta; a justificativa por H-LF1 é indireta.
- B-6. §0: "R$ 1.000 só opera com mínimo de US$ 5" omite que com política "piso" opera com mínimo 10 (−8,94%, está no §2.1).
- B-7. §1(3): "não vira lucro" para a rarefação; as faixas de k=4 e k=8 incluem lucro (+37, +84) por variância; o texto reconhece "por variância" só para k=8.

## O que CONFIRMOU por reprodução independente
1. `op_autopsia.py` e `op_arquiteturas.py` rodados do zero: JSON idêntico byte a byte (única diferença: o campo `tempo_s`).
2. Totais do registro refeitos em `Decimal` a partir de quantidade e preços de referência: bruto −135,58; taxas 405,29; slippage 202,64; líquido −743,51; 131 vencedoras. Bate também com o registro.
3. MAE/MFE: 40 operações sorteadas (semente fixa) reimplementadas por mim (janela [entrada, saída), `zipfile` + Decimal) contra `mv_resultado.csv`: 40/40, máx |dif| 4,8e-7 pontos percentuais; também `sem_ult`. Convenção ref_entrada = fechamento da vela e−1 e saída = fechamento da última vela: sem exceções na amostra.
4. Anatomia: 129/131, 297/298, 69/61/168, top-10/20/30 (346,35/655,20/943,02; parcela 21,25/40,21/57,87%; líquido sem top-k) e R1/R2/R3 no top-10 (3/−112,39; 1/−35,34; 10/−287,11) e totais (+13,7; +121,65; +121,67) reproduzidos com código próprio. Gini 0,518 / HHI conferem.
5. Estatística: AUC (postos médios) = contagem de pares de Mann–Whitney em 300 casos com empates (diferença 0); Holm = implementação independente (diferença 0); PSR, DSR/sr0, Sharpe e Sortino conferem com as fórmulas de Bailey/López de Prado; PBO (CSCV) coincide com reimplementação própria, inclusive com empates.
6. Causalidade temporal (`revfin_scripts/lookahead.py`): alterando em 0,5x a 2x todas as velas FUTURAS (>= e): 0/429 características de entrada mudam; checkpoints: 0/2.109 mudam ao perturbar velas >= e+k; universo de checkpoint só com posições abertas (421/411/407/377/314/179); mediana 720 = `c[e-720:e]`; decisões de C e D (entradas e saídas até T) idênticas ao perturbar tudo >= T em 3 pontos de corte; replay R1–R3: 648 disparos, 0 decisões mudam ao perturbar as velas após t (exceto a abertura de t+1, o preço de execução). Não encontrei lookahead nas decisões; o baseline de Q1 (média incondicional) usa o futuro, mas é só referência de atribuição (ver M1).
7. Motor A–G: validação com quantidades do registro reproduz exatamente −743,51/−135,58/607,93; lógica de piso/rejeição e nocional mínimo conferida à mão para R$ 500 (5% = US$ 4,55 < 5; piso eleva para 0,00006 BTC ≈ 5,66%); 41% dos sorteios G abaixo de A e 0,4% acima de zero conferem com o JSON; tabela 2,1 e valores citados no §0/§2 batem com `op_comparacao.json`.
8. Controladoria: −135,58/405,29/202,64/−743,51 batem do zero com Decimal; percentuais 18,2/54,5/27,3 e 82% corretos. B1–B7 que passaram: ver M5.
9. Testes: `pytest tests/test_op_operacao_financeira.py tests/test_an_afirmacoes.py tests/test_fc_metricas.py tests/test_fc_controladoria.py`: 57 passed.
10. Sumário executivo (§0) reflete o que foi medido nos números; nenhum resultado negativo foi suavizado; as fragilidades (h = 72, D exploratório, N = 24 invertendo Q5, 1 de 22 regras com IC > 0 e Holm 0,53) estão declaradas. As ressalvas são as de interpretação (M1 a M3).

## Não consegui verificar
- Ordem real "código rodado vs pré-registro commitado" (M4.4).
- Filtros reais da corretora, câmbio, execução intrabarra de alvo/stop (NÃO VERIFICADOS também pelos autores).
- Candles de 2026-12-16 em diante (proibido) e o conjunto reservado.
- Suíte completa do repositório (só os 4 arquivos de teste dos alvos).
- `verificar_429.py` e CSV original do gestor (indisponíveis, não executados por regra).

## Reproduzir
```
PY=<scratchpad>/venv24q/Scripts/python.exe
$PY -I research/homologacao/operacao/op_autopsia.py <vision_zips> out/autopsia.json     # cmp com docs/homologacao/dados/op_autopsia.json
$PY -I research/homologacao/operacao/op_arquiteturas.py <vision_zips> out/comparacao.json  # idem exceto tempo_s
$PY -I docs/revisao/revfin_scripts/indep_mae.py <vision_zips> <raiz_do_repo>   # MAE/MFE 40 ops + totais Decimal
$PY -I docs/revisao/revfin_scripts/indep_an.py  <vision_zips> <raiz_do_repo>   # anatomia, R1-R3
$PY -I docs/revisao/revfin_scripts/stat_chk.py                                   # AUC/Holm (caminhos relativos ao scratchpad)
$PY -I docs/revisao/revfin_scripts/hostil.py                                     # entradas hostis fc_metricas
$PY -I docs/revisao/revfin_scripts/lookahead.py <vision_zips>                    # perturbação de velas futuras
```
(Os scripts usam caminhos relativos do scratchpad do revisor; ajuste `sys.path`.) Saída-chave de 7 (M1): `ponto deriva -89.17; IC95 incluindo incerteza do baseline (blocos 7d): [-398.07, 248.56] sd 165.8`.
Saída-chave de M5: `resumo_serie periodos_ano=0 !! ZeroDivisionError`; `dsr N=inf !! StatisticsError`; `psr nan ref -> nan`; `cagr 1->1e300 30d !! OverflowError`.
