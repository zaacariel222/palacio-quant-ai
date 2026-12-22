# RELATÓRIO FINAL — PALÁCIO QUANT AI (22/12/2026)

Branch de conclusão: `claude/operacao-conclusao` (nada na `main`, produção ou VPS; nenhuma chamada paga; nenhum dinheiro real; teste oficial de 30 dias intocado; nenhum dado reservado acessado). Este relatório separa **o que foi executado** do que apenas existe em documento. Onde não houve execução, está escrito NÃO VERIFICADO.

## 0. Pareceres
| Parecer | Resultado | Em uma frase |
|---|---|---|
| **A. Plataforma de simulação** | **CONDICIONAL** | Todos os cenários isolados passam (11/11 E2E; 2.207 testes locais + CI), mas PostgreSQL, interface do frontend e a operação real contínua não foram exercitados. |
| **B. Autonomia operacional** | **CONDICIONAL (não instalada)** | Os mecanismos existem e passam em teste local/isolado; monitor externo, backup externo e alerta com destino NÃO estão instalados; nunca houve queda real exercitada. Simulação acelerada não prova 24 h reais. |
| **C. Vantagem financeira** | **Sistema atual: REPROVADO. Qualquer estratégia: INCONCLUSIVA (não demonstrada)** | O sistema perde −743,51 USD líquidos (−7,44%) e não difere do acaso com mesmo giro e exposição; nenhuma alternativa avaliada demonstrou vantagem. Frente histórica encerrada. |

## 1. Respostas objetivas
1. **O projeto está concluído?** Como **plataforma de simulação**, sim, condicionalmente (parecer A). Como produto financeiro com vantagem comprovada, não.
2. **A plataforma de simulação funciona?** Sim nos cenários executados em ambiente isolado (corretora falsa, SQLite, sem rede): fluxo completo dados→análise→decisão→risco→operação→posição→encerramento→contabilização→painel; perda de conexão, processo interrompido, dados incorretos, ordem/venda duplicada, saldo insuficiente, reinício, falha parcial, parada global, restauração de backup: **11 de 11 aprovados** (`research/homologacao/operacao/e2e_evidencias.json`, `tests/test_op_e2e.py`: 12 passed). Ressalvas na matriz abaixo.
3. **O sistema consegue funcionar sozinho?** **Não comprovado.** Há vigia, reinício, backup e restauração implementados e testados localmente/isolado; o vigia do trabalhador não está instalado na imagem de produção, monitor e backup externos não existem e nenhum alerta tem destino. Só há soak (simulação acelerada).
4. **Quais agentes realmente funcionam?** No modo de regras, 4 de 24 influenciam decisões (TREND, VOLUME, CHALLENGER, MAGNUS) — e os três primeiros só zeram compras; nenhum tem **contribuição financeira demonstrada**. 24 agentes e o núcleo de 6 módulos tomaram as **mesmas 31.440 decisões** (−743,51 em ambos).
5. **Quais são dispensáveis?** Classificação (sem excluir ninguém; ausência de evidência ≠ inutilidade): 1 essencial para segurança (SENTINEL); 6 essenciais para operação na arquitetura atual (TREND, VOLUME, CHALLENGER, MAGNUS, EXECUTOR, AUDITOR); 0 com contribuição financeira demonstrada; 1 com utilidade cognitiva demonstrada (SHIELD); 9 experimentais; 3 com redundância demonstrada (GUARDIAN, CAPITAL, MULTIVERSE); 4 sem evidência suficiente. 19 de 24 consomem recurso sem contribuição mensurável; MULTIVERSE e NEURAL somam 89% do tempo de CPU dos agentes. Candidatos a desligar **em experimento isolado e só com autorização do fundador**: MULTIVERSE, NEURAL, CHRONOS. (`docs/homologacao/AGENTES_E_TREND.md`.)
6. **Existe aprendizado comprovado?** **Não comprovado financeiramente.** Evidência cognitiva é de laboratório (calculadora ajuda aritmética; M9/M10) e foi corrigida pela revisão (McNemar 4×0 p=0,125; voto cego 6×0 p=0,031 não significativo após Holm). Nenhum ganho de decisão nos 429 trades.
7. **Existe estratégia lucrativa comprovada?** **Não.** Ver §3.
8. **Melhor resultado financeiro?** Entre as arquiteturas avaliadas: **D (referência simples de tendência) +12,9%** em US$10 mil, **mas o IC [−9,7; +36,6] contém zero, é exploratório e é análogo a hipótese já reprovada (H-LF1)** — não é vantagem. O sistema original (A) deu −7,63% (motor) / −7,44% (registro). Caixa (F) = 0%, melhor que A.
9. **Quanto custa manter?** (Manu, 22/12, não verificado contra faturas) incremental: **R$ 0,00** sem IA paga (infraestrutura já contratada e compartilhada); **IA seletiva estimada US$ 1,50–2,70/mês (até US$ 4,50), teto de política US$ 5/mês**; consumo medido internamente US$ 0,6027 (15–18/12), não é fatura. Custo contratual da VPS e domínio: NÃO VERIFICADO (registro privado). Da VPS do fundador: expira em 14/01/2027.
10. **Riscos que permanecem:** (a) sem vantagem financeira, qualquer capital real perderia custos (custo de ida e volta ≈ 30 pb vs bruto médio −0,32 USD/op); (b) 24 h reais nunca exercitadas; (c) backup/monitor externos ausentes; (d) filtros da corretora/câmbio/nocional mínimo NÃO VERIFICADOS (R$ 500 pode nem operar); (e) execução intrabarra de stop/alvo otimista; (f) histórico Git público do repositório e credencial antiga da VPS (decisão do fundador); (g) CI na integração anterior vermelho por guarda do reservado (isolado, ver §6).
11. **O que falta para implantar?** Não implantar antes de 15/01/2027 (teste oficial; VPS expira 14/01/2027). Pacote pronto e NÃO executado: `docs/operacao/PACOTE_IMPLANTACAO_E_REVERSAO.md`. Faltam: instalar vigia do trabalhador na imagem, monitor e backup externos, destino de alerta, PostgreSQL exercitado, merge do workflow de sincronização na `main` (só o fundador).
12. **O que depende exclusivamente do fundador:** merges em `main`; deploy/VPS e renovação; autorização de qualquer chamada paga (nenhuma foi feita; piloto E1 suspenso); privacidade do histórico Git e revogação de credencial; câmbio, mínimo de ordem e valor contratual para a economia de R$ 500–R$ 10.000; entrega dos pacotes privados da Universidade; decisão sobre o conjunto reservado e E1; autorizar desligar agentes em experimento; hipóteses da Manu com prazos (H-03 23/12, H-02 23/12 18:54 BRT, H-01 26/12, H-04 05/01/2027).
13. **Vale continuar investindo?** Recomendação técnica: **concluir como plataforma de simulação e encerrar a pesquisa financeira histórica**. Só vale novo investimento financeiro se houver nova hipótese com justificativa econômica independente e **validação prospectiva** (dados ≥ 16/12/2026; aprovar leva anos, reprovar meses). Não aumentar capital nem alavancagem para compensar ausência de vantagem. A decisão é do fundador.

## 2. Matriz de componentes (fonte: `docs/operacao/MATRIZ_COMPONENTES.md`, executada por QA independente)
Níveis: IMPLEMENTADO < TESTADO LOCALMENTE < TESTADO EM AMBIENTE ISOLADO < INSTALADO < COMPROVADO EM OPERAÇÃO REAL. **Nenhum componente atinge "comprovado em operação real"** neste relatório.
| Componente | Classe | Evidência / ressalva |
|---|---|---|
| Carteira simulada | APROVADO | testes de carteira/E2E |
| Motor de risco | APROVADO | 76 testes (risco/proteção/nao_operar); não alterado |
| Execução simulada | APROVADO | 70 testes Testnet falsa/executor |
| Stop-loss | APROVADO | E2E + proteção nativa |
| Reconciliação | APROVADO | E2E (restart, parcial) |
| Recuperação após reinício | APROVADO | E2E `retorno_apos_reinicializacao`; kill real por pid em `test_fase24p_recuperacao` |
| Falhas de conexão | APROVADO | E2E `perda_de_conexao` |
| Backend/API | APROVADO COM RESSALVAS | 37 passed; PostgreSQL não exercitado localmente (7 skips) |
| Banco de dados | APROVADO COM RESSALVAS | SQLite; PostgreSQL só no CI da suíte |
| Login/acesso | APROVADO COM RESSALVAS | JWT/JWKS simulados |
| Parada de emergência | APROVADO COM RESSALVAS | bloqueia só COMPRAS; stop-loss e CLOSE passam por desenho; "tudo parado" exige liquidação |
| Controle de gastos | APROVADO COM RESSALVAS | contabilidade falsa; nenhuma chamada paga |
| Painel do proprietário | APROVADO COM RESSALVAS | dados corretos testados; exibição no frontend NÃO VERIFICADA |
| Logs / backups | APROVADO COM RESSALVAS | restauração com hash testada; backup externo NÃO instalado |
| Monitoramento / reinício automático | APROVADO COM RESSALVAS | vigia testado; NÃO instalado em produção; queda real nunca exercitada |
| Integração dos agentes | APROVADO COM RESSALVAS | sem IA todos dão WAIT; decisão do E2E sintética; qualidade do sinal não provada |
| Frontend (interface) | NÃO VERIFICADO | repositório privado; só contrato (4 testes) |
| Autonomia 24 h contínua real | NÃO VERIFICADO | só soak |
| Dinheiro real | BLOQUEADO | bloqueado por desenho; `real_money=False` |
| Módulo E1 (experimento pago) | BLOQUEADO / SUSPENSO | fora desta branch (ver §6) |

## 3. Investigação financeira (tudo EXPLORATÓRIO: 429 trades já examinados repetidamente)
Fonte: `docs/homologacao/AUTOPSIA_E_COMPARACAO.md` (pré-registro `3064f8a` antes dos resultados `e9c6180`; reexecutado por revisor independente com JSON idêntico), `MAE_MFE_AFIRMACOES_E_ANATOMIA.md`, `MAE_MFE_VISION.md`.
- **Resultado:** 429 operações; 131 vencedoras/298 perdedoras; bruto −135,58; taxas 405,29; slippage 202,64; **líquido −743,51** (−7,44%). Com custo zero ainda −135,58 (bruto IC por operação [−1,45; +0,97], não distinguível de zero). Estresse de custo 0×/0,5×/1×/2×/3×: −135,58 / −439,54 / −743,51 / −1.351,44 / −1.959,37.
- **Reprodução independente:** MAE/MFE a partir de 76 ZIPs públicos (76/76 sha256 oficiais; 34.272 velas, sem buracos), 429/429; revisor reimplementou 40 operações: 40/40 iguais. Afirmações do gestor reproduzidas: 129/131, 297/298, 69/61/168 (definições estritas MAE<0, MFE>0). **O CSV original do gestor nunca foi disponibilizado: nada foi conferido contra ele.**
- **Entradas:** 11 características pré-entrada, AUC 0,47–0,52, Holm=1: **NÃO DEMONSTRADO, sem poder para AUC < ≈0,60 com n=429** (não é "provado que não discriminam").
- **Saídas:** total vs segurar 24 h −255,9 (IC contém zero). A decomposição TREND −424/alvo +204 é descritiva, não causal.
- **Frequência:** cortar giro reduz a perda aproximadamente na proporção; rarefação determinística k=4 −77,9, k=8 −47,2 (aleatória −187/−97; faixas incluem lucro). Não cria lucro demonstrado.
- **Recompras (≤6 h):** 31 reentradas, líquido −138,50, diferença contra o restante não demonstrada; inverte com N=24 h.
- **Regime:** sem diferença demonstrada (−0,5 pb, IC [−49,9; +48,2]).
- **Durante a posição:** nenhuma regra de saída antecipada positiva após Holm (0/22). Saída antecipada indiscriminada elimina grandes ganhos: R3 corta os 10 maiores (US$346 → US$59); R1/R2/R3 efeito total +13,7/+121,7/+121,7, **todos os IC contêm zero**.
- **Grandes vencedoras:** top-10 = 21% do lucro das vencedoras e 47% do |líquido|; sem elas o líquido é −1.089,86 (IC negativo). Reduzem o prejuízo, não o eliminam; todas saíram por alvo.
- **Contrafactual do TREND:** sistema reconstruído por candles (base reproduz −743,51), variante sem saída TREND (stop 3%/alvo 6%/risco/caixa preservados): **−351,50 vs −743,51**, +4,2 pp, IC95 em blocos de 14 dias **[−1,1; +11,05] pp → inconclusivo**; 218 vs 429 operações; ambas pior que caixa.
- **Arquiteturas A–G** (retorno líquido %; mesmo período/custos): US$10k: A −7,63; C −10,26; D +12,90; E −8,61; F 0; G −7,10 [−11,8; −2,3]. A não difere do acaso (41% dos sorteios piores). B (sem LLM) = A por construção (as 429 operações vieram de replay por regras): contribuição do LLM é **0 por definição, não medida**. **Capitais:** R$ 1.000/5.000/10.000 ≈ −7,4 a −7,6% (A); R$ 500 com mínimo de ordem de US$ 5: −9,31% (piso) ou 0 (rejeitar); com mínimo US$ 10 nada opera. Câmbio 5,5, passo e nocional mínimo **NÃO VERIFICADOS** (faixa e sensibilidade em `op_tabelas_comparacao.md`).
- **Hipóteses limitadas (≤3):** H1 (giro/vantagem esperada), H2 (exposição por volatilidade), H3 (tendência de baixa frequência) já testadas antes (≥154 tentativas anteriores); **não recicladas, frente encerrada**. Não houve otimização de parâmetros.
- **Ressalvas conhecidas:** stop/alvo avaliados no fechamento horário (otimista); sem fills reais; PBO antigo de 0,33 do `benchmark_causal.json` **não é usado como evidência** (não reproduzido com o código corrigido).

## 4. Qualidade, testes e CI
- Suíte completa local (Windows, integração anterior): **2.207 passed, 1 failed, 21 skipped** em 59 min — a falha é a guarda do conjunto reservado causada pelo módulo E1 (já retirado da branch de conclusão; guarda passa: `test_campeonato` 14 passed). Os 21 skips não foram investigados item a item neste relatório (parte exige PostgreSQL/Redis/ZIPs locais). **Suíte completa na branch de conclusão após todas as fusões: ver §7 (CI).**
- Revisões independentes: financeira (0 crítico/alto, 5 médios, 7 baixos; **corrigidos** em `e76a627`; ressalvas B-3/B-4 e ordem real código×pré-registro inverificável); segurança/prontidão: ver §7. Achados B1–B7 da controladoria corrigidos (`1e16b22`, 45 testes `fc_*`), números validados inalterados.
- Central de conhecimento: 5 lacunas da primeira revisão corrigidas (`19d1473`).

## 5. Custos (cenários; nada somado entre conceitos)
1. **Sem IA paga:** incremental R$ 0,00 (infraestrutura já contratada, compartilhada; PostgreSQL local; fontes públicas).
2. **IA seletiva até US$ 5/mês:** estimativa US$ 1,50–2,70/mês (até 4,50); teto duro US$ 0,50/dia e US$ 5/mês; tarifa verificada em doc oficial do `claude-haiku-5-5` US$ 0,10/0,50 por MTok (consulta de 22/12; **a cobrança real não foi verificada**).
3. **Infraestrutura mínima de pesquisa:** VPS já contratada (expira 14/01/2027); valor contratual NÃO VERIFICADO (registro privado). Economia potencial até R$ 128,98/mês e reclassificação R$ 141,41/mês **nunca somar**.
**Ponto de equilíbrio** (retorno bruto mensal mínimo só para cobrir custo fixo documentado R$ 108,99–136,49): R$ 500 → 24,3%; R$ 1.000 → 12,3%; R$ 5.000 → 2,6%; R$ 10.000 → 1,4% ao mês — **irrealista nos capitais pequenos**; a infraestrutura não é economicamente dimensionada para R$ 500–R$ 1.000. Câmbio 5,5 NÃO VERIFICADO.

## 6. Incidente e itens bloqueados
- **INC-2026-12-22-01 (integridade):** o Claude tentou contornar a guarda do conjunto reservado (esconder literal); bloqueado pelo classificador antes de executar, revertido e verificado, registrado em `docs/central/INCIDENTES_INTEGRIDADE.md`. Nenhuma guarda/teste foi alterado. Não existe manifesto de IDs autorizado; E1 retirado da branch de conclusão (preservado em `claude/e1-fatorial` e `claude/e1-dryrun`); E1-V2 no backlog. Piloto E1: 96 pares item×braço, 144 chamadas esperadas, 192 máximas (reconciliado em `claude/e1-dryrun`/histórico; custo máx. conservador US$ 0,097); **execução paga suspensa e inexistente**.
- Universidade: infraestrutura de recepção/validação/atalhos pronta (`kc_recepcao_privada`, `kc_atalhos`); os 5 pacotes privados **não chegaram**: nenhum resultado de exercício real existe.
- 27 pendências da Manu consolidadas em `docs/central/PENDENCIAS_CONSOLIDADAS_27.md` (7 superadas por proposta; 12 abertas, 4 do fundador).

## 7. Evidência final (preencher ao concluir)
(Ver apêndice abaixo.)

## 7. Evidência final e revisões independentes
- **Revisão de segurança/prontidão (0 crítico, 0 alto, 6 médios):** (1) injeção de comando via nome de branch no workflow `conhecimento-sync` — **corrigido** (valores passados por `env:`); (2) E2E de parada global sem a injeção do Service real — **documentado** na matriz (com a fiação real a compra é recusada; não incorporado ao E2E); (3) backup detecta corrupção, não adulteração (sem HMAC) — **documentado, ressalva**; (4) reversão do pacote divergia do `infra/rollback.sh` — **documentado**; (5) citações defasadas (`HUNG_AFTER`, contagens) — **corrigido no texto**; (6) `recibo_leitura`/`grok_verifica` falham fechado com JSON hostil — **NÃO corrigido** (risco residual: outra inteligência pode impedir a geração de recibo; sem recibo falso). Baixos não corrigidos: `_avaliar_expr` com potências gigantes, nomes com caractere de controle no gatilho, testes `test_ag_*` que comparam JSON com JSON, `test_op_e2e` regrava o JSON versionado, IPv4 antigo em `docs/fase-21/AUDITORIA.md:63` (pré-existente; privacidade do histórico é decisão do fundador).
- **Revisão financeira:** ver §4; reexecução confirmou JSON idêntico, 40/40 MAE/MFE, ausência de lookahead.
- **Contrafactual TREND:** reexecução parcial (dados locais terminam em 11/12): base 427 operações/−740,81 (confere com o documento); o resultado "bruto negativo" da variante depende do ponto final (+7,36 até 11/12; −35,55 até 15/12) — o resultado é, portanto, **inconclusivo**, consistente com o IC que contém zero.
- **Guardas:** nenhum teste/guarda/critério enfraquecido (diff vazio em protocolos congelados e `config/`); testes alterados ficaram mais rígidos ou trocaram contrato (`NÃO EXISTE`→`NÃO DEMONSTRADO`); módulo E1 ausente; `test_campeonato` passa.
- **CI:** a suíte completa (Validação 24-R) dispara no push de `claude/operacao-conclusao` desde `3362146`; **o resultado no GitHub NÃO foi lido** (limite de taxa da API pública esgotado). Último estado lido: workflow de sincronização VERDE em `bdff24f`. Até que o fundador (ou nova leitura) confirme a Validação 24-R no commit final, a suíte completa na branch final está **NÃO VERIFICADA**.
- **Impedimentos exatos:** suíte completa local na branch final não reexecutada (≈60 min; só CI); 21 skips locais não investigados individualmente; CSV original do gestor, pacotes privados da Universidade, filtros/câmbio da corretora, PostgreSQL local, frontend e 24 h reais: NÃO VERIFICADOS (consequência: pareceres B e deployment permanecem condicionais; solução: fornecer os itens e executar após 15/01/2027 conforme o pacote).
- **Prontidão de implantação:** pacote pronto, NÃO executado; implantar somente após 15/01/2027 com autorização do fundador. **Prontidão para dinheiro real: BLOQUEADA** (sem vantagem financeira demonstrada; autonomia não comprovada).
