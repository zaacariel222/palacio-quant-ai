# Pré-registro — hipóteses de baixa frequência (commitado ANTES de qualquer resultado)

Data: 2026-12-21. Exploratório (todo o histórico já foi consultado; ver `AUDITORIA_RECOMENDACOES_GROK.md`). Nenhum parâmetro será alterado depois de ver resultados.
Se alguma regra abaixo se mostrar inexecutável, o desvio será registrado em seção "Desvios" sem apagar este texto.

## Dados
* Pasta local `dados24u` (fora do git; variável de ambiente), arquivos `BTCUSDT_1d.csv` e `ETHUSDT_1d.csv` (open_time ms, open, high, low, close, volume), spot, candles diários UTC.
* **Corte duro:** só candles com `open_time` ≤ 2026-12-14 00:00 UTC (último candle FECHADO antes de 2026-12-15 00:00 UTC; nada a partir de 2026-12-15 é lido). Nenhum dado ≥ 2026-12-16; semente `24t-HOLDOUT` não usada. Registrar hash SHA-256 e cobertura (primeira/última data, nº de candles, lacunas) no relatório.
* Janela de simulação: do primeiro dia com 30 retornos disponíveis até o corte. Não há escolha retrospectiva de período.

## Execução (comum)
* Sinal calculado com o fechamento do dia d (candle fechado). Ordem executada na **abertura do dia d+1 (00:00 UTC)**, ao preço de abertura, com custo. Nunca no mesmo candle do sinal.
* Spot, sem alavancagem, sem venda a descoberto. Capital inicial US$ 10.000, repartido **fixo 50% BTC / 50% ETH** (dois "bolsos" independentes; o bolso sem posição fica em caixa). Sem rebalanceamento periódico entre bolsos (só mudança de sinal altera a posição).
* Encerramento final: posições abertas são liquidadas no fechamento do último dia, **com custo de saída**.
* Custos oficiais: taxa 0,10% por lado + slippage 0,05% por lado (premissas do projeto). Spread **não** é somado (já embutido no slippage; evita dupla contagem); só entra como cenário de sensibilidade explícito.
* Cenários de custo (pré-definidos): `baixo` (0,075% + 0,02%), `oficial` (0,10% + 0,05%), `elevado` (0,10% + 0,10%), `estresse` (0,15% + 0,20%). Separar no relatório: **custo observado** (taxa de tabela da Binance, conferida na página oficial pela biblioteca de conhecimento; medições de livro do HF-3 quando houver) e **custo estimado** (slippage = premissa).

## H-LF1 — TSMOM de 30 dias (referência congelada)
Em cada bolso: `ret30 = close[d]/close[d-30] - 1`. Se `ret30 > 0` → 100% do bolso comprado; senão → caixa. Sem histerese. Parâmetro único 30 (não será variado; a sensibilidade L = 20 e 60 é **somente descritiva**, fora do Holm, rotulada como já testada na Fase 06).

## H-LF2 — controle de volatilidade (variante independente de H-LF1)
Mesmo sinal de H-LF1; tamanho da posição no bolso = `min(1, alvo / vol20)` onde `vol20` = desvio-padrão dos retornos diários dos 20 dias até d, anualizado (×√365), `alvo = 40%` (fixo, não otimizado). Reajuste só quando o tamanho-alvo difere do atual em mais de 10 pontos percentuais da exposição (banda para controlar custos). Máximo 1 (sem alavancagem). **Interpretação obrigatória:** melhoria de drawdown/risco por menor exposição NÃO é evidência de poder preditivo; comparar com B&H de MESMA exposição média.

## H-LF3 — rotação lenta BTC/ETH/caixa
Decisão a cada segunda-feira (UTC), com o fechamento de domingo. Ativos fixos: BTC, ETH (não escolhidos retroativamente). Calcular `ret30` de cada. Candidatos = ativos com `ret30 > 0`. Carteira = 100% no candidato de maior `ret30`; sem candidato → 100% caixa. Histerese: só troca de ativo se o novo líder superar o atual em mais de 5 pontos percentuais de `ret30`; se o ativo atual passar a `ret30 ≤ 0`, sai para caixa (ou para o outro, se positivo). No máximo uma troca por semana. Capital único (sem bolsos). Custos em cada troca (venda + compra).

## Comparadores (todos com os mesmos dados, custos, capital e janela)
1. Caixa (0%). 2. Comprar e manter 50/50 BTC/ETH (compra no 1º dia, liquida no último, com custos). 3. Comprar e manter com **exposição equivalente**: fração constante igual à exposição média da estratégia, mesma janela, com custo de entrada/saída. 4. Estratégia original: sistema atual em 2025–2026 (429 operações, `OPERACOES_24K.json`), só na janela comum; rotular janela curta. 5. Referência determinística simples: SMA 20/50 diária long/caixa por bolso (já conhecida; custo oficial). 6. Controle aleatório com giro equivalente: 1.000 trajetórias com semente 20261221, mesma fração do tempo em posição e mesmo número de mudanças de posição por bolso (entradas/saídas em dias aleatórios).

## Métricas e estatística
Retorno líquido composto, drawdown máximo, Sharpe e Sortino (diários anualizados), profit factor (por operação fechada), nº de operações, meses positivos/negativos, pior sequência de perdas (operações), custos totais (US$ e % do capital inicial), estabilidade por regime e IC95%.
* IC95%: bootstrap estacionário em blocos de 20 dias, 5.000 reamostragens, semente 20261221, para (a) diferença de retorno diário médio contra o comparador 3 e contra o caixa, (b) diferença de Sharpe contra o comparador 3.
* Regimes (causais, definidos sem olhar resultado): (R1) BTC acima/abaixo da própria média de 200 dias no fechamento anterior; (R2) volatilidade realizada de 20 dias do BTC em tercis calculados com dados até aquele dia (expanding); (R3) ano-calendário.
* Família de testes: {H-LF1, H-LF2, H-LF3} × {contra caixa, contra B&H de exposição equivalente} = **6 testes**, correção de Holm (α = 0,05 unilateral). Sharpe deflacionado (Bailey & López de Prado) com `N = 145` (136 declarados nas hipóteses anteriores + 6 + 3 desta rodada) e sensibilidade `N = 300`, `T` em anos reais; premissa de independência declarada como limitação.
* Walk-forward: janelas de 12 meses consecutivas não sobrepostas (folds anuais); relatar TODAS as folds, sem escolher a melhor.

## Critério para "candidata a teste prospectivo" (todos obrigatórios)
(1) retorno líquido composto > 0 no cenário `oficial`; (2) limite inferior do IC95% da diferença contra B&H de exposição equivalente > 0 e p de Holm < 0,05 contra o caixa; (3) drawdown máximo ≤ o do B&H 50/50; (4) retorno > 0 no cenário `elevado`; (5) resultado líquido positivo em ≥ 2 dos 3 grupos de regime R1/R2 e em ≥ 60% das folds anuais; (6) supera o controle aleatório de giro equivalente (percentil ≥ 95). **Se qualquer um falhar: "nenhuma estratégia aprovada".** Mesmo se passar: apenas "candidata a teste prospectivo" (o histórico está contaminado); promoção a produção exige sombra prospectiva e autorização do fundador.

## Agentes (missão 7)
Contribuição de TREND, NEURAL, VOLUME, EINSTEIN, ORACLE e MAGNUS só com sinais históricos que realmente existam no repositório/dados locais (`cache_camp`, sinais reais das funções determinísticas). ORACLE e MAGNUS dependem de IA paga e **não têm sinal histórico**: não inventar; entregar apenas o contrato de exportação e a ferramenta de ablação (leave-one-out) testada com sinais sintéticos rotulados como tal. Pergunta de cada ablação: houve melhoria líquida real ou só redução do número de operações (comparar com controle aleatório do mesmo giro)?

## Viabilidade financeira (missão 8)
Capitais R$ 500, 1.000, 5.000, 10.000, 50.000; câmbio como parâmetro declarado (cenários R$ 5,00, 5,50 e 6,00 por US$; NÃO VERIFICADO o câmbio atual); custos fixos mensais de infraestrutura e IA lidos de `docs/homologacao/CUSTOS_E_MEMORIA.md` e do contrato da VPS (VPS pago até 14/01/2027; IA teto US$ 5/mês); ponto de equilíbrio = retorno mensal necessário para cobrir custos fixos; resultados históricos aplicados ao capital sem projeção. Não é promessa de rentabilidade.
