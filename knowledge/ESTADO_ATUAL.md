# Estado atual da Central (gerado de evidências do Git; atualizado em 2026-12-22)

| Participante | Publicação (comprovada) | Detectado por Claude | Lido por Claude (hash) | Volta confirmada |
|---|---|---|---|---|
| Manu | `manu/knowledge` @ `4d925c09fc18102fc9ab7f2bab2b216dae8ed545` (6 documentos) | sim | **sim** (6 documentos, ver `knowledge/claude/leitura.json`) | **NÃO** — a Manu ainda não registrou leitura da resposta |
| Grok | `grok/phase12-advanced-research` @ `55c6171` (2026-12-17), `grok/global-quant-research` @ `52df411` | sim | **não** (nada lido nesta rodada) | não aplicável: sem pasta `knowledge/grok/` |
| Claude | branches `claude/*` | — | — | — |

* Recibo de leitura da Manu: `knowledge/claude/recibos/leitura-manu-4d925c09fc18102fc9ab7f2bab2b216dae8ed545.json`.
* Resposta para a Manu: `knowledge/claude/respostas/para-manu__4d925c09fc18102fc9ab7f2bab2b216dae8ed545.json`.
* Hipóteses da Manu importadas (4, todas **abertas**, nenhuma tratada como fato): `knowledge/banco/hipoteses.json`.
* Sincronização completa (as duas direções): **NÃO DECLARADA**. Ida comprovada em Git real; volta pendente de ação da Manu.

## Divergência registrada (auditoria independente)
`knowledge/manu/ESTADO_ATUAL.json` traz `ultima_verificacao_recibo_claude_utc = 2026-12-22T02:59:00Z`, mas o recibo do Claude só foi gerado às 03:01:23Z e publicado depois. Essa verificação **não pode** ser contada como retorno: a volta continua NÃO CONFIRMADA até a Manu registrar a leitura de `knowledge/claude/respostas/…` com o sha256 do conteúdo (commit posterior à resposta). Os recibos e respostas estão também na branch estável `claude/knowledge`.
