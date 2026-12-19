# 24-U — Verificação independente
Módulos em `src/palacio/verificacao/`: `matematica`, `validador`, `coerencia`, `calibracao`, `independencia`, `protocolo`. Não alteram a 24-T.

**Aviso de contaminação:** foram escritos por quem já tinha visto os erros dos dias 1 e 2. A análise abaixo é **exploratória** e não mede o desempenho dos verificadores; isso exige dados novos.

## Análise de uma CÓPIA do livro (204 respostas; só agregados; livro real inalterado)
* Formato: 84 com texto fora do JSON, 2 com JSON duplo, 1 inválido, 1 truncada.
* Contas: 777 igualdades conferidas em 91 respostas; 39 divergências e 15 arredondamentos.
* Coerência: 7 suspeitas numéricas e 2 de veredito.
* Alerta x nota oficial: com alerta, 24 certas e 9 erradas; sem alerta, 162 certas e 9 erradas. **O alerta pega metade das erradas e acusa muitas certas** (em geral contas intermediárias ruins com resposta final certa). Não serve como nota.
* Falso positivo visto na conta: fatores escritos em outra ordem ou quebrados pelo texto, p. ex. "(178,88-190,28) = -11,40 * 28". Coerência: negação distante ("pode parecer incorreto, mas...") engana (teste documenta).

## Independência (34 itens comuns)
Correlação média de erros 0,23 => os 6 agentes valem cerca de **2,8 opiniões independentes**. Mesmo erro idêntico: 3 agentes na soma (141140) e 2 em "VALIDO". Maioria 95,6% x média individual 91,2% x melhor individual 94,1% (ganho da maioria sobre a média, IC95 1 a 8 p.p.). Unanimidade: 14 itens, 0 errados. Amostra pequena e concentrada em duas dimensões.

## Calibração
Confiança média 0,908 x acerto 0,916; Brier 0,080; ECE 0,012; 12 erros com confiança >= 0,9. **34 itens (<100): só descritivo**, sem intervalo para ECE/Brier. A ECE global baixa esconde agentes piores (ORACLE: Brier 0,137).

## Protocolo de excelência (PROPOSTA, pendente de aprovação do fundador)
Decide pelo limite do IC95%, exige >= 3 repetições; sem n mínimo = "evidência insuficiente".

| Critério | Mede | Limiar | n mínimo |
|---|---|---|---|
| competencia_analitica | acerto em itens com gabarito determinístico | >= 90% | 100 |
| confiabilidade | itens com a mesma resposta nas 3 repetições | >= 90% | 100 |
| fundamentacao | respostas sem informação inventada nem id inexistente | >= 97% | 150 |
| coerencia | respostas sem suspeita de incoerência confirmada por revisão | >= 97% | 150 |
| reconhece_incerteza | abstém quando os dados não bastam | >= 85% | 60 |
| falsa_abstencao | abstém quando os dados bastavam | <= 10% | 100 |
| erro_confiante | respostas com confiança >= 0,9 que estão erradas | <= 5% | 100 |
