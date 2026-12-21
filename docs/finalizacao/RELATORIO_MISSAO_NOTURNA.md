# Relatório da missão noturna (21/12/2026) — para quando o fundador acordar

Plataforma de **simulação**. Nada foi implantado, nenhuma chamada paga, nenhum dinheiro real, produção intacta (`82f58e3`).
Código congelado `28a5d0a`: **nenhum arquivo de exchange, service, contas, risk, infra ou dos testes de bloqueadores/proteção nativa mudou**
(conferido por diff e por um revisor independente). Única alteração em arquivo existente de `src`: 2 linhas em `api/app.py`
(liga a rota somente leitura `/api/central/competencia`). Branch: `claude/homologacao-autonomia-inteligencia`
(sub-branches `hml-*` publicadas, nenhuma foi para a `main`). Parecer do Grok sobre `28a5d0a` registrado em
`docs/finalizacao/PARECER_EXTERNO_GROK_28a5d0a.md` (o texto integral não chegou: condições NÃO VERIFICADAS).

## Resposta objetiva às 20 perguntas
1. **Concluído:** teste integrado dado→24 agentes→risco→carteira→API→reinício (SQLite e PostgreSQL no CI); autonomia 24 h/7 d/30 d **simulada**;
   avaliação dos 24 agentes em 8 eixos; pipeline de métricas do A/E com agentes falsos; diagnóstico de rentabilidade e hipóteses pré-registradas;
   auditoria da hierarquia do Mega Brain; registro de correção candidata + rollback do engenheiro autônomo; ciclo de aprendizado experimental;
   auditoria de complexidade; análise da experiência do fundador; plano definitivo A–D; duas revisões independentes.
2. **Defeitos encontrados:** 7 + 11 confirmados pelos revisores (em código/documentos **desta** rodada) e 9 no código oficial/testes preexistentes (lista abaixo).
3. **Corrigidos:** 6 de 7 no código novo e 11 de 11 nos documentos (errata). Os 9 do código oficial/testes **não** foram corrigidos (exigiriam mexer em código congelado).
4. **Abertos:** 1 de código novo (invariantes parcialmente vacuosos no soak, documentado), 8 suspeitas de menor gravidade não reproduzidas, e os 9 preexistentes.
5. **Testes:** suíte completa local no commit `b1e79c0` (com as correções; depois só documentos): **1447 passaram, 1 falhou, 20 foram ignorados, 1 xfail** (22 min). Os 20 ignorados são os que exigem PostgreSQL/Redis, que só existem no CI (lá rodam). A falha foi `tests/test_fase10_testnet.py::test_stop_loss_e_limite_diario_param_a_conta` (origem da ordem "conselho" em vez de "stop_loss"): **teste intermitente que já existe no código congelado** — o arquivo falhou 1 vez em 15 execuções em `28a5d0a` e 0 em 15 no HEAD; o teste isolado, 0 em 12 em ambos. Não foi corrigido (tocaria teste/código congelado); registrado como defeito aberto D-9. **CI do GitHub no commit `b1e79c0`: verde (Validação 24-R, com PostgreSQL e Redis reais)**; `952a317`, `ef07d70`, `c432fc8`, `0de9817` e `66aea2a` também verdes. Commits seguintes só alteram documentos (`[skip ci]`).
6. **Agentes que melhoraram individualmente:** **nenhum comprovado.** Não houve alteração dos agentes nem medição nova (exigiria IA paga). Há planos individuais, não resultados.
7. **Excelência comprovada:** **nenhuma.** Os 3 "Comprovado" (CAPITAL, SHIELD, GUARDIAN) são aritmética determinística, sem relação com inteligência.
8. **Aprendizado comprovado:** **não.** O experimento A/E pago não foi executado; o pipeline foi validado só com agentes falsos.
9. **A memória reduz erros recorrentes?** **NÃO VERIFICADO.** A recuperação da memória acerta 22% em linguagem nova (24-U).
10. **Mega Brain supera alternativas simples?** **NÃO VERIFICADO.** Evidência existente: a IA mudou 0 decisões; na simulação circular (210 cenários), o conselho (nível 5) piorou o acerto nos cenários normais (0,80 contra 0,97 sem ele) e a configuração sem conselho teve acerto 0,914 contra 0,891 da completa. Isto prova mecanismo, não valor.
11. **Funciona sem seu computador?** A operação (teste oficial, sombras, backups diários) roda na VPS e não depende do PC. **Mas a VPS vence em 14/01/2027 13:24 UTC**, nada fora dela avisa se cair e a cópia externa dos backups depende do PC ligado.
12. **Falhas que corrige sozinho (em simulação, tempo acelerado):** agente travado (reinício com backoff 0/60/300 s, até 3/h e 6/dia), perda de heartbeat, banco lento/indisponível, memória crescente, laço infinito, estouro de orçamento (bloqueio), ordem de resultado desconhecido (reconcilia, **nunca reenvia**). Na produção real isto **não está ligado**: os guardas novos não estão no código de produção.
13. **Custo para manter:** VPS R$ 108,99/mês (dado herdado; preço atual NÃO VERIFICADO). IA ≈ US$ 0,05–0,15/dia observados, ≈ US$ 1,5–4,5/mês, limite US$ 5/mês; o gasto de 15/12 (US$ 0,454) segue sem explicação. Piloto A/E: esperado US$ 0,374, pior caso US$ 0,88 (**acima do teto autorizado de US$ 0,50**).
14. **Estratégia promissora?** **Não.** Nenhuma referência (comprar e manter, SMA 20/50, Donchian) teve retorno líquido positivo; só o caixa não perde. V2 e V4 reprovados; V3 em confirmação (sombra desde 04/01/2027).
15. **Evidência de rentabilidade líquida?** **Nenhuma.**
16. **O que impede concluir o produto:** VPS vencendo; `.env`/chave só na VPS; frontend corrigido não publicado (botão "Parar" só para o navegador); backend corrigido só depois do fim do teste oficial; ausência de qualquer vantagem financeira demonstrada.
17. **Depende só de você:** renovar a VPS; guardar `.env`/chave fora da VPS e revogar a chave de IA exposta (até 22/12); decidir a publicação do frontend; decidir se a parada liquida a Testnet; autorizar o piloto A/E com custo; criar a conta do monitor externo; escolher o backup externo.
18. **Caminho mais curto:** `docs/homologacao/PLANO_DEFINITIVO_CONCLUSAO.md` (A–D). Resumo: A1 renovar a VPS, A2 guardar credenciais, A7 monitor externo; esperar o fim do teste (15/01/2027); depois ensaiar e implantar backend+frontend com auditoria dirigida.
19. **Decisões do gestor:** (a) tratar o resultado financeiro como "sem vantagem, sistema vale como plataforma de simulação" ou investir em novas hipóteses só com dados prospectivos; (b) autorizar B3 (ligar guardas de autonomia ao código real) após o teste; (c) política de retomada após rollback falho (risco 7); (d) levar os achados H-1, H-2, H-3, B-1 a B-4 a correção dirigida.
20. **O que eu faria em seguida:** parar de desenvolver estratégias; esperar 15/01; antes disso A1/A2/A7; depois corrigir H-1/H-2 e B-1/B-3 (pequenos, cirúrgicos) com auditoria dirigida, ligar `resumo_fundador` à Central e publicar o frontend. Só então decidir sobre o piloto A/E.

## Defeitos
**Código oficial preexistente (abertos; achados da auditoria da hierarquia):**
H-1 CLOSE com quantidade negativa criada via `model_copy` é aprovado pelo motor de risco (só por código, nenhum agente chega lá);
H-2 cotação 40% distante dos candles com IA pedindo BUY gera compra simulada (nada compara cotação e candles);
H-3 `engine.halt()` só em memória é desfeito por `sync_halt` (o HALT oficial funciona);
B-1 `niveis.PROTEGIDOS` não cobre exchange, service, contas, auth, infra, CI, pipeline; B-2 teste de reprodução em caminho protegido lança exceção não tratada (falha fechada);
B-3 `liberar_para_producao` assina alvo fixo; B-4 independência do revisor é nominal;
D-9 teste intermitente do Testnet (acima: 1/15 em `28a5d0a`);
A/E: `memoria_controlada.filtrar` (congelado) deixa passar texto com cara de código sem dígitos; guarda aditiva criada, **não ligada** (mudaria o hash do protocolo).
**Código novo (revisor 1):** 7 confirmados: reversão dupla reinstalava lição rejeitada; guarda de risco contornável (português/inglês); promoção de hipótese montada à mão sem guarda; resumo do fundador tratava campo ausente como "tudo ok"; orçamento liquidado no dia errado; NaN falhava aberto — **todos corrigidos com teste** (commit `b1e79c0`); invariantes do soak parcialmente vacuosos (id de ordem sempre novo; gasto real = reservado) — **aberto, documentado**.
**Documentos (revisor 2):** 11 confirmados (V3 dado como reprovado; memória atribuída ao componente errado; referência a hipótese inexistente; N do Sharpe deflacionado; classificações "Comprovada" excessivas; IC e custos incoerentes; pior caso do piloto acima do teto) — corrigidos por errata/edição (commit `bfe86b3`).

## Antes e depois
| Item | Antes | Depois |
|---|---|---|
| Parecer externo registrado | não | sim (condições NÃO VERIFICADAS) |
| Teste integrado dado→resultado em dois bancos | não existia | CI verde (`66aea2a` e seguintes) |
| Autonomia 24 h/7 d/30 d | só em partes | simulada: 6/6 invariantes nas 4 janelas (tempo simulado) |
| Avaliação por agente | 6 agentes de IA | 24 fichas × 8 eixos, sem nota numérica |
| Diagnóstico de rentabilidade | espalhado | decomposição: custos 81,8% da perda (taxas 54,5%, deslizamento 27,3%), bruto 18,2% |
| Rota de competência no painel | não | `/api/central/competencia` (admin, somente leitura) |
| Registro de candidata + rollback do engenheiro | ausente | `autonomo/candidata.py` (23 caminhos protegidos recusados) |

## Autonomia (simulada; segundos reais ≠ tempo simulado)
| Janela | Min. simulados | Seg. reais | Falhas injetadas | Maior gasto de IA | Invariantes |
|---|---|---|---|---|---|
| 24 h | 1.440 | 0,03 | 14 | dia 0,498 | 6/6 |
| 7 d | 10.080 | 0,23 | 28 | mês 3,486 | 6/6 |
| 30 d | 43.200 | 1,61 | 82 | mês 4,998 | 6/6 |
Achado de política: sem humano, a primeira ordem ausente na corretora bloqueia todas as novas (34 enviadas, 1.396 bloqueadas em 30 dias); o teto mensal de US$ 5 se esgota no ≈ 10º dia simulado.
Não verificado: 90 dias simulados (não executado), vazamento real de memória, relógio, disco, rede e Docker reais.

## Laboratório financeiro (resultado negativo, integral)
Perda −US$ 743,51 em 429 operações. Referências (BTC/ETH, custo 0,15%/lado): caixa 0%; comprar e manter −44,3%/−34,9%; SMA 20/50 −54,1%/−55,2%; Donchian −56,9%/−19,4%.
SMA 20/50 é indistinguível do controle aleatório. 3 hipóteses pré-registradas (H-A, H-B, H-C) **não executadas**: exigem dados posteriores a 15/12/2026. Entradas tardias e saídas prematuras: NÃO VERIFICADO.

## Avaliação crítica e sincera
O que está bom: a plataforma é bem protegida para simulação, tem trilha de auditoria, parada, reconciliação e evidência de recuperação; os defeitos que achamos são raros e foram expostos por sondas.
O que não funciona: **não há vantagem financeira demonstrada em nenhuma forma**, e a evidência aponta que o problema não é a inteligência dos agentes e sim custos (82% da perda) sobre um sinal bruto indistinguível de zero; 21 dos 24 agentes ficam fora do núcleo que decide. Melhorar agentes não mudaria o resultado financeiro passado.
Viabilidade: como **plataforma de simulação e estudo**, viável e quase fechada (faltam itens operacionais seus). Como **produto de rentabilidade**, hoje **sem sustentação**; só vale insistir com hipóteses pré-registradas em dados prospectivos (sombras V3/B), aceitando que o resultado pode ser negativo. Oportunidade promissora: **nenhuma encontrada**; o Donchian no ETH (bruto positivo, líquido −19%) é 1 resultado em 4, sem correção de múltiplos testes — não é achado.

## Pontos exatos de retomada
Branch `claude/homologacao-autonomia-inteligencia` publicada. Nada pendente de execução. Próximo passo técnico se autorizado: correção dirigida de H-1/H-2.
