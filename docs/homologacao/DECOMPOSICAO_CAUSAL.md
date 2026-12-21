# Onde está o problema financeiro? Decomposição causal (somente simulação; EXPLORATÓRIA)

> Estado: **pré-declaração**, commitada ANTES de qualquer execução. Resultados são acrescentados depois, sem alterar esta seção. Nada é otimizado; as famílias refutadas não devem ser insistidas.

## Universos
- **U1:** as 429 operações históricas (`research/fase24/auditoria_24k/OPERACOES_24K.json`), com candles locais (corte < 2026-12-16).
- **U2:** as operações dos competidores do campeonato (mesmo motor, sinais em cache local, reproduzidos e conferidos contra `docs/homologacao/dados/campeonato.json`).

## Componentes e métodos
1. **Entradas.** Retorno bruto médio a N = 1, 4, 12, 24, 72 h a partir da abertura da vela de entrada, comparado à distribuição nula de entradas aleatórias do mesmo ativo, mesmo número por ativo e mesma janela (treino e teste separados), 5.000 sorteios, semente 20261222. Veredito: "sem qualidade de seleção demonstrável" se o IC95% (bootstrap em blocos de 7 dias) da diferença contra o nulo incluir 0 (alfa Bonferroni 0,05/5 = 0,01 por horizonte); "entradas piores que o acaso" se o IC inteiro < 0; "melhores" só se IC inteiro > 0 em todos os horizontes.
2. **Saídas.** Mesmas entradas reais, saídas alternativas pré-declaradas e decididas só com informação até o fechamento (executam na abertura seguinte): S1 tempo fixo 24 h; S2 tempo fixo 72 h; S3 trailing stop de 3% sobre a máxima de fechamento, sem alvo, máximo 168 h; S4 sem saída por sinal (stop 3%, alvo 6%, máximo 168 h); S0 saída real. **Teto oráculo (rotulado TETO TEÓRICO, inalcançável):** melhor preço de abertura de saída em até 168 h. Líquido por operação com nocional fixo de US$ 500 e 0,30% de ida e volta; IC95% por bootstrap em blocos de 7 dias; diferença pareada contra S0. Limitação declarada: sobreposições e limites de carteira ignorados.
3. **Custos.** Ponto de equilíbrio por operação = 0,30% de movimento (ida e volta, premissa do simulador). Frequência de operações com movimento bruto >= 0,30%; razão custo/|bruto|; resultado se o custo fosse zero e o dobro. Decomposição aditiva: líquido = bruto − custos.
4. **Ausência de vantagem estatística.** (a) IC95% por bootstrap em blocos do bruto e do líquido por operação (U1 e cada competidor de U2); (b) teste de permutação das datas de entrada (mesmo ativo e duração) para a soma bruta de U1; (c) teste de sinal-permutação por blocos para a média por operação.
- **Veredito por componente** com intervalos: o componente é "causa demonstrável" se a evidência o separa do acaso; senão "não demonstrado". Famílias "refutadas" (critério pré-declarado): IC95% da diferença contra o caixa no teste inteiro < 0 (de `campeonato.json`) **e** retorno de treino < 0. As demais: "não confirmadas" (sem evidência a favor); nenhuma é declarada vencedora.
