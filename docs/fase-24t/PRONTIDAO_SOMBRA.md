# Missão 4 — Prontidão da sombra de 14 dias (NÃO iniciada; nada instalado na VPS)

Base: `docs/fase-24s/MODO_SOMBRA.md` e a réplica real de 2.000 ciclos (Windows). **Medido no laboratório ≠ medido na VPS**: nenhuma medição Linux/VPS da sombra existe ainda.

## Consumo esperado
| Recurso | Medido no laboratório | Projeção 14 dias (672 ciclos = 1/h × 2 ativos) |
|---|---|---|
| Memória (RSS do processo) | 255 MB no início → 318 MB após 2.000 ciclos (oscila; pico +64 MB) | ≈ 255–290 MB (ESTIMADO); limite do monitor 512 MB e +64 MB de crescimento |
| CPU | 0,34 s/ciclo médio, 0,95 s máx. | ≈ 230 s de CPU em 14 dias (≈ 0,02% de 1 núcleo) — a Ollama usa 1,2 CPU em rajadas, a sombra é desprezível; roda com `nice 19` |
| Disco | 150 MB por 2.000 ciclos (≈ 75 KB/ciclo) | ≈ 50 MB (+ relatórios diários) ⇒ < 100 MB; limite do monitor 500 MB; disco da VPS 79 GB livres |
| Rede | — | 2 leituras públicas de candles/hora (somente leitura); nenhuma escrita externa |
| IA / custo | 0 (agentes de IA desconectados) | US$ 0 |

## Impacto sobre os testes oficiais
Nenhum por desenho: processo, pasta e banco SQLite próprios; **sem acesso ao banco, Redis, credenciais ou parâmetros da produção**; não escreve em nenhum serviço existente; parâmetros congelados por hash (V3 intacto). Riscos residuais: competição por CPU/RAM no mesmo host (mitigada por `nice 19`, carga máx. 1,9 e RAM) e uso do mesmo IP para dados públicos (2 requisições/hora: desprezível). **Regra:** os resultados da sombra **não podem ser usados para ajustar parâmetros** do teste oficial (a avaliação oficial é a partir de 15/01/2027).

## Garantias de isolamento (testadas em laboratório)
Recusa de partida com credencial de corretora/IA/Telegram/Supabase no ambiente; bloqueio de rede externa (`socket`) e de DNS para fora do loopback com registro das tentativas; impedimento de importar módulos de corretora/contas/Telegram; revalidação a cada ciclo; ordens só no livro simulado; relatórios com aviso de descritivo. **Limite:** o bloqueio vale para o processo Python; a defesa real é a ausência de credenciais.

## Procedimento de interrupção
1. Automática: o monitor cria o arquivo `PARAR` na pasta da sombra e novos ciclos são recusados.
2. Manual: criar o arquivo `PARAR` (ou parar o processo/serviço da sombra, e **somente ele**, por PID/nome).
3. Retomada: só após o fundador remover `PARAR` e a causa estar documentada; o checkpoint atômico retoma sem duplicar.
4. Remoção completa: apagar a pasta da sombra e o serviço dela; a produção não depende dela.

## Critérios de aprovação (para considerar a sombra bem-sucedida, ao fim de 14 dias)
Todos: (a) ≥ 95% dos ciclos esperados processados (≥ 638 de 672) e 0 ciclos abortados por defeito do código; (b) diários com cadeia de hash íntegra; (c) 0 tentativas externas bloqueadas e 0 credenciais detectadas; (d) memória < 512 MB e crescimento < 64 MB, disco < 500 MB; (e) 0 paradas automáticas não explicadas; (f) 0 impacto observável nos testes oficiais (carga/latência da produção sem piora atribuível); (g) relatórios diários completos e auditoria por agente sem lacunas.
**Aprovação operacional ≠ prova de vantagem financeira** (≈ 9 operações em 14 dias não provam nada).

## Critérios de reprovação (qualquer um)
Credencial ou rede externa detectada; hash de diário inválido; ordem fora do livro simulado; alteração dos parâmetros congelados; carga do host > limite por > 3 ciclos; efeito na produção; perda de ciclos > 5%; vazamento de memória (crescimento contínuo > 64 MB); qualquer evento que exija reiniciar serviço de produção.

## Custos possíveis
Incremental **R$ 0** (mesma VPS, sem IA, sem API paga). Custos indiretos: tempo de operação humana; se a VPS expirar em 14/01/2027 sem renovação, a sombra de 14 dias (a partir de ≈ 19/12) **termina antes** (≈ 02/01/2027), dentro da validade.

## Riscos existentes
1. Medições só em Windows; Linux/VPS **NÃO VERIFICADO** (mitigação proposta: rodar a réplica no CI Linux e/ou nos primeiros 2 dias com limites apertados).
2. Contenção de CPU com a Ollama (rajadas de 1,2 CPU).
3. Fonte de dados real ainda não testada ao vivo (a réplica usa candles históricos; falhas/atrasos da fonte são cobertos por testes, não por observação).
4. Resultado financeiro de curto prazo ruidoso e tentador para ajuste de parâmetros (proibido).
5. A sombra roda **sem IA**; ela valida a infraestrutura, não os agentes.
6. Mudança necessária em produção para instalar o serviço (**depende de autorização**; não feita).

## Decisão
**Pronta tecnicamente em laboratório; NÃO autorizada a iniciar.** Pré-requisitos adicionais antes de pedir autorização: medição Linux (CI) e checklist de partida de `docs/fase-24s/MODO_SOMBRA.md`.
