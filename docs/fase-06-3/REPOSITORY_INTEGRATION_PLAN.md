# Revisão dos repositórios e plano de integração — Fase 06.3 (14/12/2026)

Nada foi mesclado na `main` de nenhum repositório. Não houve force-push. As contribuições da Muse, da Lovable e do proprietário foram preservadas.

## Quais eram os "três repositórios" do relatório anterior

Na verdade são **2 repositórios no GitHub e 3 cópias de trabalho locais**:

| Cópia local | Repositório | Uso |
|---|---|---|
| `audit` | `zaacariel222/palacio-quant-ai` (público): backend Python | Serviço, agentes, pesquisa |
| `feaudit` | `zaacariel222/palacio-quant-ai-9174984f` (privado): site da Lovable | Branches de pesquisa e integração do site |
| `fecap` | Mesmo repositório do site | Segunda cópia, usada para a correção de arredondamento de capital |

O relatório anterior contou cópias de trabalho como se fossem repositórios. Fica corrigido aqui.

## Backend — todas as branches em relação à `main` (b1ca974)

| Branch | Atrás / à frente | Autor do último commit | CI | Natureza |
|---|---|---|---|---|
| `integration/implantacao` | 0 / 8 | Claude | sucesso (014aa60) | Produção: Docker Compose, Caddy, backup, scripts da VPS |
| `research/fase-06-3` | 0 / 28 | Claude | sucesso (4 execuções, nenhum teste pulado) | Inclui `research/fase-06`, `fase-06-2` e `profitability-audit` (todas ancestrais). Mistura pesquisa (`research/`) com código de produção (`src/palacio`: fontes, ficha, painel) |
| `research/fase-06-2`, `research/fase-06`, `research/profitability-audit` | 0 / 23, 15, 2 | Claude | nunca rodou (gatilho só existia para `feat/**`, `integration/**` e `main`) | Pesquisa; contidas na 06.3 |
| `grok/global-quant-research` | 0 / **37** (eram 17 no início da 06.3) | proprietário | **nunca rodou** | CPCV, purged k-fold, Deflated Sharpe, PBO, Newey-West e Lo, mais 18 arquivos em `research/grok`. **Escreve em `src/palacio/quant` e `src/palacio/backtest`** (caminho de produção) |
| `muse/quant-research-lab` | 0 / 7 | proprietário (Muse) | nunca rodou | `lab/` e `quant-arena/`: laboratório separado, 58 arquivos |
| `muse/3d-assets` | 26 / 38 | proprietário (Muse) | nunca rodou | 132 arquivos de assets 3D. **Divergiu da main** (26 atrás) |
| `muse/market-intelligence` | 21 / 0 | Muse | — | Já incorporada na main |
| `integration/lovable-frontend`, `integration/palacio-quant-core`, `integration/palacio-quant-official` | atrás, 0 à frente | Claude | — | Já incorporadas na main |
| `feat/base-simulacao` | 25 / 1 | Claude | — | Base antiga com 1 commit (`.gitignore`). Candidata a arquivamento, a critério do proprietário |

## Site — branches em relação à `main` (8518a55)

| Branch | À frente | Natureza |
|---|---|---|
| `research/fase-06-3` | 15 | Inclui `research/fase-06`. Novos: `sentinel-integrity.ts` (+15 testes), `agent-card.ts` (+3 testes), scripts de pesquisa |
| `research/fase-06` | 12 | Laboratório de replay (`research/`) |
| `research/profitability-audit` | 4 | Auditoria |
| `claude/escritorio-3d-v2` | 7 | 3D |
| `claude/escritorio-3d-v5-muse` | 4 | 3D com assets da Muse |
| `claude/corrige-arredondamento-capital` | 2 | Correção de arredondamento |
| `claude/supabase-oficial` | 2 | Supabase |

O repositório é privado e o `gh` não está instalado aqui, por isso **a CI do site não pôde ser consultada**.

Localmente, na `research/fase-06-3`: 78 testes, **77 passam e 1 falha**. A falha é `world.test.ts › entre andares passam pelo elevador uma única vez`: a coordenada final z esperada era −1,35 e veio −1,1. Ela é **anterior à 06.3**: nenhum arquivo 3D foi alterado nesta fase, e a falha vem dos commits de 3D já presentes na base. `tsc --noEmit` passa.

## Problemas encontrados

1. **Funcionalidade duplicada: dois sistemas de agentes.**
   - O site tem um pipeline próprio em TypeScript (`src/lib/agents/pipeline.ts`), com os seis agentes "pendentes" e um SENTINEL que dá HALT.
   - O backend tem os 24 agentes em Python, com os seis implementados e um SENTINEL que só objeta.
   - As decisões e os resultados dos dois **não são comparáveis entre si**. A Fase 06.2 mediu o do site.
   - Recomendação: o site deve consumir os agentes do backend (`/api/office`, `/ws/events`, `/api/agents/{id}/card`) quando houver backend, e manter o pipeline local só no modo Demonstração e no laboratório de replay.
2. **Funcionalidade duplicada: estatística de validação.**
   - `research/fase06/validate.py` tem bootstrap em blocos, Holm e walk-forward.
   - A branch do proprietário `grok/global-quant-research` traz Deflated Sharpe, PBO e CPCV em `src/palacio/quant` e `src/palacio/backtest`.
   - Não há conflito de arquivos. Recomendação: depois da revisão, a pesquisa futura deve usar os módulos do proprietário, que são mais completos para seleção múltipla, e manter Holm para famílias pequenas.
3. **Incompatibilidade de API.** As rotas novas (`/api/sources`, `/api/agents/{id}/card`, `/api/operations/health`) só existem na `research/fase-06-3`. O site da `main` não as chama, e o `AGENTS.md` da Lovable permite chamar só rotas existentes. A integração precisa acontecer **primeiro no backend**.
4. **Código experimental misturado com produção.**
   - `research/fase-06-3` traz pesquisa e também mudanças em `src/palacio`.
   - `grok/global-quant-research` escreve em `src/palacio/quant` e `src/palacio/backtest` sem testes de CI.
   - Recomendação: integrar em PRs separados (ver plano).
5. **Branches sem CI.** `grok/**` e `muse/**` nunca rodaram a CI. A partir de agora `research/**` roda.
6. **Dependências.**
   - O backend declara como obrigatórios só pydantic, PyYAML e numpy. FastAPI, psycopg, redis e langgraph são extras.
   - As dependências de pesquisa (scikit-learn, LightGBM, XGBoost, CatBoost, Optuna, SHAP, hmmlearn, statsmodels, SciPy, pandas) ficam **só** no ambiente isolado `venv-pesquisa`, com lock em `research/fase062/requirements-pesquisa.lock.txt`. Não entram na produção.
   - O trabalhador de pesquisa precisa só de numpy (Dockerfile próprio).
7. **Testes pulados.**
   - Localmente ficam 12 pulados, por falta de FastAPI, PostgreSQL e Redis.
   - Na CI, **nenhum** pode ser pulado: há um passo que falha se houver "skipped".
   - Há 10 marcações `skip`/`importorskip` no backend, todas condicionadas a dependências opcionais.
8. **Alterações pendentes.** Nenhuma alteração local sem commit nas cópias de trabalho, fora o estado de execução (dados), que não é versionado.
9. **Documento do proprietário com orientação diferente.** `GROK_CLAUDE_HANDOFF.md`, na branch `grok/global-quant-research`, diz para "não expandir agentes". A ordem direta da Fase 06.3 pediu para tornar os seis agentes funcionais, e prevaleceu. O proprietário deve decidir qual orientação vale daqui em diante.

## Plano de integração (sem mesclar na main; cada passo é um PR que o proprietário revisa)

| Ordem | PR (base ← origem) | Conteúdo | Pré-condição |
|---|---|---|---|
| 1 | `integration/implantacao` ← `research/fase-06-3`, **só** `src/palacio`, `tests/test_fase063_agentes.py`, `config/agents/classificacao_pesquisa.json` e `.github/workflows/ci.yml` | Fontes monitoradas, ficha, painel | CI verde (já está na branch de origem). Conflito esperado só em `ci.yml` e `PROJECT_STATUS.md`, que é texto |
| 2 | `main` ← `integration/implantacao` | Implantação + 06.3 de produção | Revisão do proprietário; decisão sobre a VPS |
| 3 | `research/integracao-pesquisa` ← `research/fase-06-3` (`research/**`, `docs/fase-06-3`) | Pesquisa e trabalhador prospectivo | Fica fora da main enquanto for experimental |
| 4 | Branch de revisão ← `grok/global-quant-research` | Módulos estatísticos do proprietário | Ligar a CI nela (renomear para `research/**` ou abrir PR); escrever testes para `src/palacio/quant/*` |
| 5 | Site: `claude/integracao-backend-063` ← `research/fase-06-3` (`src/services/agent-card.ts` e o teste) | Contrato da ficha e do painel | Depois do passo 2, para a rota existir. A Lovable liga a UI do clique 3D |
| 6 | Site: SENTINEL v2 | `sentinel-integrity.ts` no pipeline local | Decisão do proprietário com base em `SENTINEL_REVIEW.md`. Não ativado por padrão |
| 7 | `muse/3d-assets` | Assets 3D | A Muse rebaseia na main atual (26 commits atrás); conferir `world.test.ts` |
