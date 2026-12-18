# Missão 7 — Viabilidade econômica (custos e ponto de equilíbrio, SEM presumir rentabilidade)

Cálculo: `research/fase24/excelencia_24s/viabilidade_s.py` → `RESULTADO_VIABILIDADE.json`. Tudo é **aritmética de custos**; nenhum retorno é previsto.

## Premissas (herdadas; câmbio e preço futuro da VPS NÃO VERIFICADOS)
VPS R$ 108,99/mês (24-P; **expira em 14/01/2027, sem renovação automática**); câmbio implícito R$ 5,72/US$ (derivado de 24-P, não consultado hoje); IA paga ≤ US$ 5/mês (política); taxa + derrapagem 0,15% por lado; ≈ 20 operações/30 dias (24-M); posição ≤ 10% e exposição ≤ 30% do patrimônio (`risk_limits.yaml`).

## Custos
* **Fixos:** VPS R$ 108,99/mês. Com IA paga no teto: + US$ 5 ≈ R$ 28,60 (variável, mas com piso de uso; tratado como fixo no pior caso).
* **Variáveis:** taxa + derrapagem × operações × tamanho da posição = 20 × 10% × capital × 0,15% = **0,3% do capital por mês** (a 20 ops).
* **Inferência local:** sem custo marginal na VPS atual (já paga), mas ocupa 18% de uma Ollama que consome 1,2 CPU.
* **APIs externas:** só mediante autorização (M4 acima).

## Retorno BRUTO mensal mínimo para cobrir os custos (% do patrimônio)
| Capital (R$) | Sem IA paga | Com IA no teto | Mesmo, sobre o capital máx. exposto (30%) sem IA |
|---|---|---|---|
| 500 | 22,1% | 27,8% | 73,7% |
| 2.000 | 5,75% | 7,2% | 19,2% |
| 10.000 | 1,39% | 1,68% | 4,6% |
| 50.000 | 0,52% | 0,58% | 1,7% |
| 100.000 | 0,41% | 0,44% | 1,4% |
| 500.000 | 0,32% | 0,33% | 1,1% |

Leitura: com R$ 500 o custo fixo exige **~22% ao mês só para empatar** (≈ 998% ao ano composto) — inviável como negócio. O custo fixo cai a 1% do patrimônio/mês apenas em ≈ R$ 10.900 de capital e a 0,1% em ≈ R$ 109.000. A conta é **simétrica**: mostra a barra a superar, não a probabilidade de superá-la. Em escalas altas a barra cai, mas capital maior traz impacto de mercado/liquidez e risco de ruína que **não** estão modelados aqui.

## Validação operacional ≠ prova estatística de vantagem financeira
* A operação sombra de 14 dias valida **operação** (dados, ordens simuladas com custos, recuperação, parada automática, relatórios). Com ≈ 20 ops/30 dias (≈ 9 em 14 dias) ela **não** consegue provar edge: qualquer média amostral com n≈9 tem erro-padrão enorme.
* Ilustração **hipotética** (não é previsão): para um σ por operação de 2% e um μ verdadeiro de 0,2% por operação, n ≈ (1,96·σ/μ)² ≈ 384 operações para IC95% que exclua zero — cerca de 19 meses a 20 ops/mês. Valores de σ e μ aqui são exemplos, não medições.
* Portanto: o teste oficial de 30 dias e a sombra devem ser lidos como **verificação de funcionamento e de que as proteções valem**, nunca como prova de lucratividade.
