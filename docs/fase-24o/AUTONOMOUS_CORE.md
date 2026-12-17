# Fase 24-O — Autonomous Core (visão geral)

Branch `claude/fase-24o-autonomous-core` (contém a 24-M e a 24-N). Código em `src/palacio/autonomo/`; testes em `tests/test_fase24o_autonomo.py` (24 testes).
**Nada em produção, nenhuma chamada paga, nenhum deploy, nenhum processo persistente.** Os adaptadores de IA são simulados.

## Peças
| Peça | Arquivo | Estado |
|---|---|---|
| Níveis VERDE/AMARELO/VERMELHO + aprovação humana assinada | `niveis.py` | funcional (testado) |
| Parada de emergência independente | `parada.py` | funcional (testado); só o fundador libera |
| Memória de incidentes (só acréscimo) | `incidentes.py` | funcional (testado) |
| Autorrecuperação (diagnóstico, procedimentos, validação, reversão) | `autorrecuperacao.py` | funcional com **ações injetadas/simuladas**; nenhuma ação real em produção existe |
| Sandbox de processo | `sandbox.py` | funcional; isolamento de processo/ambiente, **não de contêiner** |
| Engenheiro autônomo | `engenheiro.py` | funcional com gerador **simulado determinístico**; sem IA real |
| Revisor independente | `revisor.py` | funcional (testado com 7 correções defeituosas) |
| Monitor, recuperação, alertas, supervisor | `palacio/resiliencia/` (24-N) | reaproveitados, não duplicados |
| Laboratório de evolução (competência, ablação, comparação de versões) | `palacio/mega_brain/` (24-M: `evolucao.py`, `avaliacao.py`, `laboratorio.py`) | reaproveitado, não duplicado |

## Funcionamento sem o fundador (Seção 6)
| Funcionalidade | Roda na VPS sem PC/navegador/Claude Code? | Depende de API externa? |
|---|---|---|
| Pipeline dos 20 agentes de cálculo/regras (produção atual) | Sim (já roda 24 h) | Só dados de mercado públicos |
| ORACLE / PULSE | Parcial | Anthropic (Haiku); sem ela → regras (estado DEGRADADO) |
| SUPERVISOR/CHALLENGER/STRATEGIST/MAGNUS | Só em oportunidade | Anthropic (Sonnet); sem ela → WAIT (produção tem `RULES_FALLBACK=0`) |
| Monitor, supervisor independente, autorrecuperação VERDE | **Sim**, Python puro, sem IA | Não |
| Alertas e relatório diário | Sim | Telegram (envio) |
| Engenheiro autônomo com IA real | Sim, **se autorizado** | Anthropic (custo) |
| Aprovar correções, renovar VPS, DNS, credenciais, dinheiro real | **Não: só o fundador** | — |
| Claude Code | **Não é necessário em tempo de execução** (é ferramenta de desenvolvimento) | — |
Atenção: **nada disso está implantado.** "Funciona sem o fundador" é projeto e simulação, não operação observada.

## Pontos únicos de falha
VPS única (expira 14/01/2027 13:24 UTC, sem renovação automática) · PostgreSQL único · backup na mesma conta (cópia fora da VPS: NÃO VERIFICADO) · canal único de alerta (Telegram) · supervisor interno (se a VPS cai, ninguém avisa → monitor externo) · Anthropic (degrada, não para) · decisões que só o fundador toma.

## Custo de funcionamento contínuo
Hoje ≈ R$ 108,99 (VPS) + ≈ US$ 2,1 (IA) por mês. A 24-O acrescenta **R$ 0 e 0 tokens** nas rotinas (determinístico). Engenheiro com IA real, *estimativa não medida*: ≈ 4,5 mil tokens por incidente com Sonnet 5.5 (US$ 2/10 por MTok) ≈ US$ 0,02 por incidente; com o teto de US$ 5/mês e ≈ US$ 2,1 já usados, sobra ≈ US$ 2,9 ≈ 140 incidentes/mês, limitado antes pelo teto diário de US$ 0,50.
