# Missão 2 e 3 — Avaliação individual dos 6 agentes de IA e melhoria das instruções

## STATUS: A ETAPA PAGA **NÃO FOI EXECUTADA**. Todos os resultados abaixo são NÃO VERIFICADOS.
**Motivo (documentado, como a autorização manda):** o ambiente de execução do assistente **não possui credencial Anthropic** (`ANTHROPIC_API_KEY`, token e perfil `ant` ausentes — verificado, sem imprimir valores). A única credencial existente está no servidor de produção (`.env` da VPS) e na chave que foi exposta anteriormente; **não as usei**: ler/usar a chave de produção carregaria o gasto na conta da produção e contornaria o controle de quem decide, e a chave exposta deve ser tratada como comprometida. Também não ofereço números simulados no lugar: "não utilizar respostas simuladas de IA para declarar inteligência comprovada".
**Consequência:** nenhuma chamada foi feita, nenhum centavo foi gasto (US$ 0,00 de US$ 0,84).

## O que está pronto e testado para você executar (ou me autorizar a executar com chave fornecida por você)
* Runner: `research/fase24/excelencia_24t/rodar_pago_t.py` (documentado no topo do arquivo). A chave fica só no ambiente do **seu** terminal (PowerShell: `$env:ANTHROPIC_API_KEY = "..."`), nunca em arquivo nem no assistente.
* O runner: (1) recusa sem `--autorizado-24t`; (2) recusa se gerador/critérios/itens diferirem do congelado; (3) só aceita `claude-haiku-5-5` (Sonnet/Opus levantam `ModeloProibido`); (4) exige preço conhecido em `config/models.yaml`; (5) **antes de cada chamada reserva o custo máximo** e recusa se estourar: teto da avaliação US$ 0,84, parcela diária da avaliação (padrão US$ 0,10), limite diário total US$ 0,50 **somando o consumo da produção que você informa** com margem de US$ 0,10, e limite mensal US$ 5; (6) grava cada chamada (resposta bruta, tokens do `usage`, custo real, latência) em livro append-only com fsync; (7) retomável: no dia seguinte continua de onde parou, sem repetir; (8) ordem item-a-item, então uma parada deixa a amostra balanceada entre os agentes; (9) falha de rede registra o custo máximo por prudência.
* 10 testes do controle de gastos passam sem rede e sem chave (parada por dia, por mês, por teto da avaliação, retomada, só-Haiku, sem-chave ⇒ zero gasto).
* Parâmetros da API iguais aos da produção (`effort: low`, `thinking: disabled` no Haiku 5.5, `max_tokens` 400) e **instruções reais** dos 6 agentes (`config/agents/*.yaml`).
* Ensaio sem custo: `--ensaio` (transporte falso).
* Analisador: `src/palacio/cognicao/analise_t.py` — produz, por agente: avaliações, corretas, incorretas, informações inventadas, contradições, respostas sem evidência, abstenção, calibração (Brier/ECE/superconfiança), tempo, tokens e custo; mais a referência determinística lado a lado.

**Compatibilidade das instruções reais com o experimento:** os prompts de sistema reais descrevem tarefas de relatório (ex.: SUPERVISOR "sinal sempre WAIT", MAGNUS decide BUY/SELL…), enquanto os itens pedem JSON próprio; um agente pode "obedecer ao papel" e não ao formato. Isso é uma limitação **intencional e informativa** (mede se a instrução real atrapalha o cumprimento de instruções), mas **não** mede a qualidade do agente dentro do pipeline real. Registrar como limitação ao reportar.

## Métricas por agente — a preencher após a execução
| Agente | Avaliações | Corretas | Incorretas | Inventadas | Contradições | Sem evidência | Abstenção correta | Calibração (Brier/ECE) | Tempo | Tokens | Custo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ORACLE | — | — | — | — | — | — | — | — | — | — | — |
| MAGNUS | — | — | — | — | — | — | — | — | — | — | — |
| STRATEGIST | — | — | — | — | — | — | — | — | — | — | — |
| CHALLENGER | — | — | — | — | — | — | — | — | — | — | — |
| SUPERVISOR | — | — | — | — | — | — | — | — | — | — | — |
| PULSE | — | — | — | — | — | — | — | — | — | — | — |
Interpretação, quando houver dados: **uma repetição, um modelo, itens sintéticos** — com n = 180 por agente o IC95% de Wilson tem ±5 a ±7 p.p.; diferenças menores entre agentes **não** são conclusivas, e **nenhuma** competência financeira pode ser declarada.

## Missão 3 — Instruções melhoradas (HIPÓTESES, não resultados)
`src/palacio/cognicao/prompts_t.py` (`v2(agente)`): mantém o texto original como prefixo e **acrescenta** regras de rigor (abster quando faltar dado; checar premissas; separar fato de especulação; apontar contradições; refazer contas; confiança honesta; paráfrase = mesma resposta; contestar sem contestar tudo; seguir o formato) e uma regra específica por agente. Foram escritas **sem ver nenhuma resposta de modelo**, a partir da leitura dos prompts e dos requisitos da bateria; portanto são hipóteses sobre deficiências prováveis (os prompts atuais não mencionam abstenção, calibração nem checagem de premissa — **verificado por leitura**). Testes garantem que nenhuma restrição original é removida e que `config/agents` não foi tocado.
**Deficiências observadas nas respostas:** nenhuma — não houve respostas. Após a execução, o passo seguinte é comparar v1×v2 **no holdout** (180 itens que nunca foram enviados a modelo), o que exige **nova autorização de gasto** (≈ US$ 0,13 por versão por 6 agentes, ESTIMADO), pois a autorização atual cobre uma única avaliação.
