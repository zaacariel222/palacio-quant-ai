# Plano definitivo de conclusão (21/12/2026)

Base: `docs/finalizacao/PENDENCIAS.md` (21 itens) e `DEPENDENCIAS_DO_FUNDADOR.md` (18 itens), mais o que a homologação desta
rodada mostrou. **Esforços são estimativas do executor, não medidas.** "Dono" = fundador; "Gestor" = ChatGPT; "Executor" = Claude Code.
Objetivo: parar o ciclo de desenvolvimento. Escopo do "concluído": plataforma de **simulação** estável, protegida e acompanhável.
Dinheiro real e rentabilidade comprovada **não fazem parte** deste fechamento: não há evidência para nenhum dos dois.

## A — Indispensáveis (sem isto o produto não fecha)
| # | Item | Esforço | Benefício | Depende de | Responsável |
|---|---|---|---|---|---|
| A1 | Renovar a VPS até pelo menos jul/2027 (vence 14/01/2027 13:24 UTC) | minutos | evita parada total e perda do teste oficial | compra do dono | Dono |
| A2 | Guardar `.env` e chave de cifragem fora da VPS; revogar a chave de IA exposta (até 22/12) | 30 min | credenciais recuperáveis | — | Dono |
| A3 | Terminar o teste oficial (≥ 15/01/2027) e avaliar (<20 operações = inconclusivo; estender ≈72 dias) | tempo (sem trabalho) | única evidência prospectiva | A1 | Gestor + Dono |
| A4 | Implantar backend corrigido (parada, stop-loss, vigia) e frontend, **só depois** de A3 | 1 dia + ensaio | tira os defeitos conhecidos da produção (risco 9) | A3, autorização | Executor |
| A5 | Frontend: PR para main e decisão de publicar (publica as Fases 15–24 inteiras) | 2 h do dono | botão "Parar sistema" passa a parar o servidor | decisão do dono | Dono |
| A6 | Decidir se a parada do sistema liquida a Testnet (item 16) | decisão | fecha ambiguidade de contrato | — | Dono |
| A7 | Monitor externo de ausência (alguém avisa se a VPS cair) | 1 h | única proteção contra queda silenciosa | conta gratuita de terceiro | Dono cria; Executor instala |

## B — Importantes (reduzem risco; fazer se houver tempo antes de A4)
| # | Item | Esforço | Benefício | Depende de | Responsável |
|---|---|---|---|---|---|
| B1 | Backup 24 h para fora da VPS sem depender do PC ligado | 0,5–1 dia | perda máxima < 1 dia sem o PC | provedor/escolha do dono | Dono decide; Executor instala |
| B2 | Ensaiar recuperação em servidor novo e medir o tempo (hoje estimado 1–2 h, não medido) | 0,5 dia | prova de que o backup restaura | custo de servidor | Executor |
| B3 | Ligar os guardas de orçamento, de ciclo, de memória e de reinício (`resiliencia/soak.py`) ao código real | 1–2 dias + auditoria dirigida | autonomia hoje só demonstrada em simulação | autorização; teste oficial terminado | Executor |
| B4 | Nova segunda chave SSH do dono; guardar cópia das imagens das sombras fora da VPS | 1 h | acesso e reprodutibilidade | dono | Dono |
| B5 | Piloto A/E (3 agentes, teto US$ 0,50) para saber se a memória ajuda | 2 execuções, ≈ US$ 0,37 esperado | única forma de provar ou refutar aprendizado | autorização com custo | Dono autoriza |
| B6 | Decidir o "tudo parado após rollback falho" (risco 7) | decisão | define a política de retomada | — | Dono |

## C — Opcionais (só se o dono quiser; nada aqui bloqueia o fechamento)
| # | Item | Esforço | Benefício |
|---|---|---|---|
| C1 | Proteção nativa na corretora (STOP_LOSS_LIMIT/OCO) na Testnet | vários dias | cobre queda do servidor; hoje só em corretora falsa |
| C2 | Medidores faltantes de EXECUTOR e AUDITOR; cenários de crise/reversão sem agente que os reconheça | 2–4 dias | completa a avaliação dos 24 agentes |
| C3 | Execução real de 24 h no CI/VPS dos guardas de autonomia | 1 dia | transforma tempo simulado em evidência real |
| C4 | Redução de complexidade (agentes redundantes; ver auditoria de complexidade) | 2–3 dias | menos custo e superfície de falha |
| C5 | Sombra B e V3: ler resultados nas datas previstas (12/03 e ≈03/07/2027) | só leitura | evidência prospectiva de estratégia |

## D — Desnecessárias (não fazer)
| Item | Por quê |
|---|---|
| Novas rodadas de auditoria geral | ciclo encerrado pelo fundador; só auditorias dirigidas a mudanças |
| Novas famílias de estratégia (V5, novos agentes) | V2 e V4 reprovados; V3 segue em confirmação por sombra (a partir de 04/01/2027) e não está reprovado; V5 proibido; sem evidência de necessidade |
| Mais experimentos de rentabilidade sobre dados já examinados | dados 2019–2026 esgotados como teste inédito |
| Mais um "painel" do zero | a Central do proprietário e as telas existentes cobrem; só faltam dados reais e a publicação (A5) |
| Dinheiro real / rentabilidade prometida | sem evidência líquida positiva; fora de escopo |

## Caminho mais curto
1. **Agora até 22/12 (dono):** A2.
2. **Antes de 10/01 (dono):** A1, A7, decisões A6 e B6; escolher se autoriza B5.
3. **15/01/2027:** fim da janela mínima do teste oficial; Gestor avalia (A3).
4. **Depois (executor):** B3 e A4 com ensaio e auditoria dirigida; dono decide A5.
Se A1 não ocorrer, nada mais importa: a VPS para em 14/01.
