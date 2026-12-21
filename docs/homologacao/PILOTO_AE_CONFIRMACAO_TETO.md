# Piloto A/E — confirmação experimental do teto de US$ 0,50 (sem chamada paga)

Script: `research/homologacao/piloto_ae_conclusao.py` → `dados/piloto_ae_conclusao.json`; testes `tests/test_piloto_ae_conclusao.py`. Usa a **Guarda real** do código congelado (`cognicao/pago_t.py`) em livro temporário. Nenhuma API foi chamada, nenhuma credencial lida, holdout intocado, protocolo congelado intacto. Etapa paga **não executada**. Continua valendo `PILOTO_AE_TETO_050.md` (alternativas, poder).

## 1. A trava segura o teto? Resultado experimental
Plano completo (1.999 chamadas, 3 agentes, lições todas aprovadas) passado pela Guarda com o custo real por chamada = `entrada esperada + saída esperada × k`:

| k (saída real ÷ esperada) | Gasto final | Dentro de US$ 0,50 |
|---|---|---|
| 0,5 | 0,2403 | sim |
| 1,0 (esperado do protocolo) | 0,3736 | sim |
| 1,4 | 0,4802 | sim |
| **1,475 (limite para concluir)** | 0,4996 | sim |
| 1,5 / 2 / 3 | 0,4997 / 0,4995 / 0,4996 | sim (a Guarda interrompe o plano) |
| pior caso nominal (700 tokens em toda chamada) | 0,4999 | sim |
| 5,0 (**fisicamente impossível**: 850 tokens > o teto de saída de 700) | **0,5003** | **não** |

* Com k ≤ 1,475 o piloto **termina inteiro**; acima disso a Guarda para antes e a amostra fica **incompleta** (não gasta além do teto).
* Consumo já feito pela produção no dia/mês (US$ 0,20/1,00 e 0,30/3,00): o gasto do piloto continua 0,3736 (o plano se espalha por 2 a 4 dias; a Guarda respeita o limite diário total de US$ 0,50 com margem de US$ 0,10 e o mensal de US$ 5).
* **Limite honesto da trava (ataque):** se um provedor cobrar **mais que o máximo reservado** numa chamada (hipótese: cobrança 10× o reservado), o gasto real passa do teto **por aquela única chamada** (teste: US$ 0,54, excesso 0,04) e a Guarda **bloqueia a chamada seguinte**. Ou seja, a trava limita o gasto à soma dos máximos reservados; não protege contra o provedor violar o máximo. Com o modelo e o `max_tokens` fixos do projeto isso não ocorre no uso normal (o caso k = 5 mostra o mesmo efeito em escala mínima: +US$ 0,0003).
* Conclusão: "teto absoluto" = **cumprido pela trava, exceto se o provedor cobrar acima do máximo reservado** (risco residual pequeno, de uma chamada).

## 2. Custo por agente (mesmas fórmulas do protocolo; US$)
| Agente | Chamadas | Esperado | Pior caso nominal | Gasto na Guarda: k=1 | k=2 | pior caso |
|---|---|---|---|---|---|---|
| PULSE | 657 | 0,117 | 0,280 | 0,117 | 0,204 | 0,280 |
| MAGNUS | 669 | 0,128 | 0,299 | 0,128 | 0,217 | 0,299 |
| CHALLENGER | 673 | 0,129 | 0,302 | 0,129 | 0,219 | 0,302 |
Soma esperada 0,374 e pior caso 0,880 (reproduzidos). Cada agente isolado cabe em US$ 0,50 mesmo no pior caso nominal (ALT-7).

## 3. Probabilidade estimada de concluir a amostra completa
Definição: P(k ≤ 1,475). **Não há medida da saída real do piloto** (NÃO VERIFICADO). O livro de IA da produção só mostrou, para o PULSE, saídas de 151 a 320 tokens (média ≈ 206) com prompts de produção, que não são os da bateria; para CHALLENGER/MAGNUS/STRATEGIST as colunas do livro têm outra semântica (não usei). Por isso a probabilidade abaixo é **de planejamento**, com k lognormal assumido:

| Mediana de k | σ = 0,2 | σ = 0,4 |
|---|---|---|
| 0,7 | 1,00 | 0,97 |
| 1,0 | 0,97 | 0,83 |
| 1,2 | 0,85 | 0,70 |
| 1,4 | 0,60 | 0,55 |
Leitura: se a saída real média for ≤ a esperada, a chance de concluir é ≥ 83% mesmo com incerteza grande; se for 40% maior, cai para ~55–60%. **Recomendação:** antes da etapa paga, medir a saída real com 1 agente em poucos itens já corrigidos (custo de centavos, exige autorização) ou aceitar a incompletude como possível resultado.

## 4. Decisões do fundador (inalteradas)
(i) aceitar a trava como "teto absoluto" (ALT-0), (ii) exigir o pior caso nominal dentro de US$ 0,50 (ALT-7: 1 agente, novo pré-registro), (iii) autorizar valor e data de qualquer etapa paga. Nada foi executado.
