# Integrações investigadas: o que funciona, o que depende de configuração, latência real

Estado verificado em 2026-12-22. "NÃO VERIFICADO" = não existe evidência neste repositório.

| Mecanismo | Situação | Evidência |
|---|---|---|
| Git/GitHub como canal (push → `git fetch` → ler) | **FUNCIONA, comprovado na ida**: Manu publicou `4d925c09fc18…` em `manu/knowledge`; Claude detectou, leu 6 documentos com hash, gerou recibo | `knowledge/claude/recibos/`, `knowledge/claude/leitura.json` |
| Volta Claude → Manu | **CONFIRMADA pela Manu** (registro dela em `knowledge/manu/leitura.json` com SHA e hash, reconferido pelo Claude em 22/12/2026); cada nova resposta volta a ser NÃO CONFIRMADA até ela registrar | `knowledge/claude/respostas/` |
| Claude Code (esta sessão) | Executa quando o fundador abre a sessão; **não** roda sozinho em segundo plano | — |
| Manu | Declara acesso de leitura a branches/commits/docs e escrita autorizada em `manu/knowledge`; frequência de verificação **NÃO VERIFICADO** | `ESTADO_ATUAL.json` (declaração) |
| Grok | Sem pasta `knowledge/grok/` nem leitura registrada; capacidade de ler/escrever no GitHub **NÃO VERIFICADO** | branches `grok/*` antigas (2026-12-14/17) |
| GitHub Actions (`conhecimento-sync.yml`, experimental) | Disponível: só **lê** o Git, calcula pendências e publica resumo como artefato. Gatilhos: push em `claude/**`, `grok/**`, `manu/**`; cron a cada 30 min; manual. Não executa conteúdo de documentos | arquivo do workflow |
| Webhooks / GitHub Apps / MCP | **Não instalados** (exigem autorização do dono). Alternativa sem instalação: polling por `git fetch` | — |

## Latência esperada (estimativas, não medições)
- Actions por push: normalmente dezenas de segundos a poucos minutos após o push; sem garantia (filas do GitHub).
- Cron do Actions: mínimo prático ~5 min, em geral atrasa; usamos 30 min. **Em repositórios sem atividade por 60 dias o GitHub desativa agendamentos** (documentação do GitHub, a confirmar no painel).
- Leitura por sessão do Claude: depende de o fundador abrir a sessão — pode ser horas.
- Ciclo completo (publica → detecta → estuda → responde → outra identifica): limitado pela inteligência mais lenta; hoje **sem medição** da Manu/Grok.

## Prevenção de ciclos
`[skip-sync]` no commit; arquivos gerados nunca são "relevantes"; o workflow não faz commit na própria branch (só artefato); resposta é idempotente (mesmo SHA → mesmo arquivo → "duplicado").

## O workflow NÃO substitui o CI
`ci.yml` só roda em `feat/**`, `integration/**`, `research/**`, `main` e PRs. Não foi alterado nem enfraquecido. Branches `claude/**` recebem CI via `validacao-24r.yml` (lista por nome) ou via PR.
