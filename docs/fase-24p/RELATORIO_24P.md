# Relatório executivo — Fase 24-P: excelência dos agentes e validação integrada

**Branch:** `claude/fase-24p-excelencia` (base: 24-O `b3afca3`). **Produção:** intacta (82f58e3). **Nada foi implantado, mesclado na principal, pago ou conectado à VPS.** Dinheiro real continua desabilitado; teste oficial de 30 dias não foi tocado.

## 1. Resultado em uma página
| Pergunta | Resposta com evidência |
|---|---|
| Os 24 agentes foram testados individualmente? | **Sim**, nas funções reais com dependências simuladas (`COMPETENCIA_AGENTES.md`). Os 7 antes sem teste agora têm. |
| Algum agente é EXCELENTE? | **Não (0)**. Não pode ser: competência financeira não comprovada em nenhum. |
| Classes hoje (funcional, regra fixada antes) | 11 SATISFATÓRIOS · 13 PRECISAM DE MELHORIAS · 0 críticos nesta régua |
| Há rentabilidade comprovada? | **Não.** Ver `CAUSAS_RESULTADOS_NEGATIVOS.md`. |
| A integração funciona num ciclo completo? | **Sim, em simulação** (`INTEGRACAO_COMPLETA.md`). |
| Autorrecuperação com processos reais? | **Sim** (kill/queda real, sem duplicar) (`RECUPERACAO.md`). |
| Pronto para produção? | **Não** (`PRONTIDAO_PRODUCAO.md`). |

## 2. Testes: antes × depois (mesmas condições, suíte completa)
| | Passaram | Ignorados | Falharam |
|---|---|---|---|
| Fim da 24-O | 359 | 17 | 0 |
| **24-P** | **495** | **17** | **0** |
Novos: **136** (agentes 54, integração 44, protocolo 21, recuperação 8 com processos reais, sandbox 9). Reprodução: `python -m pytest tests -q -rs` (≈ 4 min). Evidências brutas: `research/fase24/excelencia_24p/` (`junit_completo.xml`, `saida_suite.txt`, `RESULTADO_24P.json`, `RESULTADO_ESTABILIDADE.json`).

## 3. Resultado individual dos 24 agentes
Tabela completa, com as três competências separadas, em `COMPETENCIA_AGENTES.md`. Resumo: agentes de função isolada — falso-OK com dado ruim em VISION 5, TREND 4, VOLUME 3, LEVELS 4, EINSTEIN 4, CHRONOS 4, MULTIVERSE 4, NEURAL 3, GUARDIAN 1, SHIELD 2, SENTINEL 7 (de 17 cenários); exceções nuas em FLOW, GUARDIAN, CAPITAL, ORACLE e PULSE. Conselho (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS), EXECUTOR e AUDITOR: testados diretamente; o EXECUTOR tem o defeito do `refresh` (item 4.3).

## 4. Defeitos
**Encontrados e corrigidos (código experimental)**
1. Validador de candles aceitava lacunas e último candle sem volume → agora detecta (`validar_candles`).
2. FLOW com livro inválido/NaN → `flow_v2` devolve "sem dados".
3. ORACLE v2 aceitava notícia malformada → recusa.
4. **Corrida real no ORACLE blindado:** gasto contado várias vezes sob concorrência (medido 3.500–5.600 em vez de 700) → trava; 700 em 15/15 (`verificar_corrida_oracle.py`).
5. Autodiagnóstico classificava HTTP 5xx/429 e orçamento esgotado como causa desconhecida → corrigido (teste).
6. Reinício entre gravar a reunião e concluir reprocessava → estado `iniciado` + conciliação pelo banco.
7. Evento antigo com chave fora da janela de idempotência reprocessava → marca-d'água.
8. Alerta de ciclo abortado nunca era enviado (só enfileirado) → `_alertar`.
9. Sandbox sem limite de memória/CPU → Job Object (Windows) / rlimit (POSIX).
**Encontrados e NÃO corrigidos (produção não foi alterada)** — lista em `PRONTIDAO_PRODUCAO.md`: SENTINEL de produção com falso-OK; 7 exceções nuas; `refresh` desprotegido; cota do ORACLE.

## 5. Recursos e limites de autonomia
Ver `INTEGRACAO_COMPLETA.md` (recursos; 500 ciclos: ≈ 0,7 s/ciclo, pico ≈ 17 MB, ≈ 66 KB/ciclo em disco) e `PRONTIDAO_PRODUCAO.md` (limites mantidos). O engenheiro autônomo: sandbox com limites de memória, CPU e processos, sem credenciais, geração ≠ aprovação, nenhum caminho de deploy (teste de ausência). O contêiner descartável tem comando restritivo (sem rede, somente leitura, sem capacidades, 0,5 CPU/256 MB) mas **nunca foi executado** (sem Docker; instalar exige autorização).

## 6. Missão 7 — 17 testes ignorados
Investigados um a um (`TESTES_IGNORADOS.md`). **Todos continuam ignorados**: 10 precisam de pacotes Python ausentes (`fastapi`, `langgraph`, `redis`), 6 de PostgreSQL e 1 de Redis (+ módulo). Rodá-los exige baixar pacotes e binários, o que não foi autorizado; o CI do repositório os executa, mas esse resultado é **NÃO VERIFICADO** daqui. Roteiro de execução com PostgreSQL descartável, isolado e sem tocar a produção está no documento.

## 7. O que é medido, o que é simulado
- **Medido:** comportamento das funções reais, queda real de processos Python, tempos e memória desta máquina, números do campeonato 24-M.
- **Simulado:** mercado (sintético, rotulado), IA, Telegram, corretora, relógio. **Nunca** é evidência de rentabilidade.
- **NÃO VERIFICADO:** qualquer coisa em produção desde 14/12 além das fichas; Linux; contêiner; CI; IA com notícias reais; 99,9 % de disponibilidade.

## 8. Missão 6 e pesquisa futura
`CAUSAS_RESULTADOS_NEGATIVOS.md` (engenharia × dados × ausência de vantagem × custos × amostra × IA) e `PROTOCOLO_PESQUISA_RENTABILIDADE.md` + `src/palacio/homologacao/protocolo.py` (pré-registro e guarda de dados reservados; 21 testes). Dados a partir de 16/12/2026 permanecem reservados; nenhum candle deles é lido pelo código da fase (teste).

## 9. Pendências que dependem do fundador
Renovar (ou não) a VPS antes de **14/01/2027 13:24 UTC**; integração somente após 15/01/2027; autorizar downloads (pacotes, PostgreSQL, Docker) para fechar os 17 ignorados e o contêiner; autorizar monitor externo.
