# FILE_COVERAGE_05_2 — Cobertura integral dos arquivos — Fase 05.2 (W5)

Data: 13/12/2026. Trabalhador W5 — Quant Research Lab, Palácio Quant AI.
Usuário: Isaac Ariel (Palácio Digital, GitHub `zaacariel222`).
Repositório auditado: `zaacariel222/palacio-quant-ai`, `main` em `b1ca974`.

## 1. Método

- A lista completa de arquivos foi obtida por listagem recursiva da árvore via API de leitura do GitHub (`get_file_contents`, sem `ref` — a API devolveu a `main`; as URLs devolvidas apontam para o commit `b1ca97445b013d1fe3888a04cd653c15d2085bad`), em 13/12/2026. Nenhum código do repositório foi executado, clonado ou instalado.
- "Lido na Fase 05" significa: o conteúdo do arquivo foi lido via API e é citado como fonte num documento da Fase 05. A fonte está indicada por arquivo. Listar o nome/tamanho de um arquivo (esta auditoria) **não** conta como leitura de conteúdo.
- "Lido na Fase 05.2": W5 **não leu o conteúdo de nenhum arquivo do backend** nesta frente (apenas a listagem da árvore, metadados). As leituras de outras frentes da Fase 05.2 não estavam consolidadas no momento desta escrita — ver §5 (pendência para o coordenador).
- Arquivos com 404 na Fase 05 (`MARKET_DATA.md`, `REALTIME_EVENTS.md`, `SIMULATION_ENGINE.md`, `DEPLOYMENT.md`, e os 8 YAMLs `config/agents/25_*` a `32_*`) **não existem na árvore** e por isso não entram no total de 110 — estão registados no §4, não inflando nem o numerador nem o denominador.

## 2. Contagem — a soma fecha

| Métrica | Valor |
|---|---|
| Total de arquivos no backend (`main` b1ca974) | **110** |
| Lidos na Fase 05 (conteúdo, com fonte) | **65** |
| Não lidos | **45** |
| Cobertura da Fase 05 | **59.1%** |
| Lidos na Fase 05.2 por W5 (conteúdo) | **0** |

Verificação: 65 lidos + 45 não lidos = 110 total. Percentual sem inflar: 65/110 = 59.1%.

### Por diretório

| Diretório | Total | Lidos (Fase 05) | Não lidos | Cobertura |
|---|---|---|---|---|
| `(raiz)` | 14 | 7 | 7 | 50% |
| `.github/workflows` | 1 | 0 | 1 | 0% |
| `config` | 3 | 3 | 0 | 100% |
| `config/agents` | 24 | 24 | 0 | 100% |
| `docs` | 3 | 3 | 0 | 100% |
| `docs/contracts` | 2 | 0 | 2 | 0% |
| `infra` | 6 | 0 | 6 | 0% |
| `scripts` | 2 | 1 | 1 | 50% |
| `src/palacio` | 12 | 5 | 7 | 42% |
| `src/palacio/agents` | 2 | 1 | 1 | 50% |
| `src/palacio/ai` | 3 | 2 | 1 | 67% |
| `src/palacio/api` | 5 | 0 | 5 | 0% |
| `src/palacio/backtest` | 2 | 1 | 1 | 50% |
| `src/palacio/data` | 5 | 5 | 0 | 100% |
| `src/palacio/orchestrator` | 5 | 4 | 1 | 80% |
| `src/palacio/quant` | 4 | 3 | 1 | 75% |
| `src/palacio/risk` | 4 | 3 | 1 | 75% |
| `src/palacio/simulation` | 2 | 1 | 1 | 50% |
| `tests` | 11 | 2 | 9 | 18% |

## 3. Tabela integral — todos os arquivos

Legenda — Fase 05: ✅ lido (fonte indicada) · ❌ não lido. Fase 05.2 (W5): — não lido por W5 (ver §5).

| Arquivo | Tamanho (bytes) | Fase 05 | Fonte (Fase 05) | Fase 05.2 (W5) |
|---|---|---|---|---|
| `.dockerignore` | 55 | ❌ não lido | — | — |
| `.env.example` | 1800 | ❌ não lido | — | — |
| `.github/workflows/ci.yml` | 1624 | ❌ não lido | — | — |
| `.gitignore` | 87 | ❌ não lido | — | — |
| `CLAUDE.md` | 3311 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `Dockerfile` | 601 | ❌ não lido | — | — |
| `INTEGRATION_REPORT.md` | 3379 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `LOVABLE_CONNECTION_GUIDE.md` | 12441 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `LOVABLE_FINAL_INTEGRATION.md` | 11964 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `Makefile` | 241 | ❌ não lido | — | — |
| `PROJECT_STATUS.md` | 3928 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `README.md` | 1100 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `TECHNICAL_AUDIT.md` | 6356 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `config/agents/01_atlas.yaml` | 477 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/02_oracle.yaml` | 553 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/03_pulse.yaml` | 478 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/04_leviathan.yaml` | 439 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/05_macro.yaml` | 405 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/06_vision.yaml` | 356 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/07_trend.yaml` | 379 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/08_volume.yaml` | 334 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/09_flow.yaml` | 376 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/10_levels.yaml` | 339 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/11_einstein.yaml` | 436 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/12_chronos.yaml` | 452 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/13_multiverse.yaml` | 406 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/14_neural.yaml` | 457 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/15_guardian.yaml` | 365 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/16_capital.yaml` | 325 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/17_shield.yaml` | 380 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/18_sentinel.yaml` | 444 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/19_supervisor.yaml` | 410 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/20_challenger.yaml` | 470 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/21_strategist.yaml` | 411 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/22_magnus.yaml` | 581 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/23_executor.yaml` | 446 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/agents/24_auditor.yaml` | 495 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `config/models.yaml` | 1648 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos); LOSS_INVESTIGATION.md §1.4 | — |
| `config/risk_limits.yaml` | 731 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `config/universal_rules.md` | 791 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `docker-compose.yml` | 3216 | ❌ não lido | — | — |
| `docs/FRONTEND_INTEGRATION.md` | 210 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `docs/IMPLANTACAO.md` | 12216 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `docs/contracts/office.schema.json` | 7996 | ❌ não lido | — | — |
| `docs/contracts/office.ts` | 2067 | ❌ não lido | — | — |
| `docs/risco.md` | 2056 | ✅ lido | PROJECT_RECOVERY.md §2 (10 docs) | — |
| `infra/Caddyfile` | 395 | ❌ não lido | — | — |
| `infra/alerts.yml` | 332 | ❌ não lido | — | — |
| `infra/backup.sh` | 626 | ❌ não lido | — | — |
| `infra/check.sh` | 2520 | ❌ não lido | — | — |
| `infra/prometheus.yml` | 140 | ❌ não lido | — | — |
| `infra/restore.sh` | 475 | ❌ não lido | — | — |
| `pyproject.toml` | 745 | ❌ não lido | — | — |
| `scripts/e2e.py` | 4555 | ❌ não lido | — | — |
| `scripts/run_simulation.py` | 2228 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/__main__.py` | 4015 | ❌ não lido | — | — |
| `src/palacio/agents/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/agents/registry.py` | 2678 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos); LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/ai/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/ai/gateway.py` | 13470 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `src/palacio/ai/providers.py` | 4537 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `src/palacio/api/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/api/app.py` | 18400 | ❌ não lido | — | — |
| `src/palacio/api/compat.py` | 4578 | ❌ não lido | — | — |
| `src/palacio/api/live.py` | 5482 | ❌ não lido | — | — |
| `src/palacio/api/painel.html` | 5626 | ❌ não lido | — | — |
| `src/palacio/auth.py` | 8184 | ❌ não lido | — | — |
| `src/palacio/backtest/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/backtest/engine.py` | 6524 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/chat.py` | 10137 | ❌ não lido | — | — |
| `src/palacio/contracts.py` | 721 | ❌ não lido | — | — |
| `src/palacio/data/__init__.py` | 0 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/data/binance.py` | 8477 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/data/intelligence.py` | 7011 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/data/stream.py` | 4223 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/data/validation.py` | 3142 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/db.py` | 5644 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/evaluation.py` | 5655 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/events.py` | 11836 | ❌ não lido | — | — |
| `src/palacio/orchestrator/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/orchestrator/analysts.py` | 12748 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos); LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/orchestrator/cycle.py` | 4935 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos); LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/orchestrator/graph.py` | 781 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `src/palacio/orchestrator/pipeline.py` | 16019 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/quant/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/quant/indicators.py` | 5355 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/quant/monte_carlo.py` | 3776 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/quant/neural.py` | 1940 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/research.py` | 1838 | ✅ lido | AGENT_AUDIT.md §1 (33 arquivos) | — |
| `src/palacio/risk/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/risk/engine.py` | 5817 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/risk/limits.py` | 975 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/risk/verifier.py` | 2614 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/schemas.py` | 3135 | ❌ não lido | — | — |
| `src/palacio/service.py` | 24376 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/simulation/__init__.py` | 0 | ❌ não lido | — | — |
| `src/palacio/simulation/broker.py` | 12483 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `src/palacio/store.py` | 10697 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `tests/conftest.py` | 2069 | ❌ não lido | — | — |
| `tests/test_access.py` | 17777 | ❌ não lido | — | — |
| `tests/test_data_backtest.py` | 4804 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `tests/test_integration_ports.py` | 4283 | ❌ não lido | — | — |
| `tests/test_pipeline.py` | 5629 | ❌ não lido | — | — |
| `tests/test_platform.py` | 12903 | ❌ não lido | — | — |
| `tests/test_protection.py` | 8058 | ❌ não lido | — | — |
| `tests/test_resilience.py` | 2598 | ❌ não lido | — | — |
| `tests/test_risk.py` | 3411 | ✅ lido | LOSS_INVESTIGATION.md §1.4 | — |
| `tests/test_service_api.py` | 4797 | ❌ não lido | — | — |
| `tests/test_system.py` | 2485 | ❌ não lido | — | — |

## 4. Arquivos ausentes (404 na Fase 05) — fora do total

Estes caminhos foram tentados na Fase 05 e retornaram 404; **não existem** no repositório em `b1ca974` e não entram nos 110 arquivos:

- `MARKET_DATA.md`, `REALTIME_EVENTS.md`, `SIMULATION_ENGINE.md`, `DEPLOYMENT.md` (PROJECT_RECOVERY.md §2).
- `config/agents/25_sherlock.yaml`, `26_darwin.yaml`, `27_argus.yaml`, `28_tempest.yaml`, `29_regime.yaml`, `30_validator.yaml`, `31_cost.yaml`, `32_judge.yaml` — os 8 especialistas propostos não existem (AGENT_AUDIT.md §1; `config/agents/` tem exatamente 24 arquivos, 01–24).
- `docs/deployment.md` (minúsculas) — também 404 (PROJECT_RECOVERY.md §2).

## 5. O que continua não coberto — leitura honesta

**45 de 110 arquivos (40.9%) não foram lidos em conteúdo por nenhuma frente da Fase 05.** Os blocos mais relevantes:

- **API e interface (`src/palacio/api/*`, `auth.py`, `chat.py`, `contracts.py`, `schemas.py`, `events.py`, `__main__.py`):** 11 arquivos, incluindo `api/app.py` (18.400 bytes, a maior rota da API) e `api/painel.html`. Nenhuma afirmação da Fase 05 sobre rotas, autenticação ou painel foi verificada contra o código — só contra a documentação.
- **Testes do backend (9 de 11):** só `test_data_backtest.py` e `test_risk.py` foram lidos. `test_pipeline.py`, `test_access.py`, `test_platform.py`, `test_protection.py`, `test_service_api.py`, `test_system.py`, `test_integration_ports.py`, `test_resilience.py` e `conftest.py` não foram lidos — nenhum teste do backend foi executado pelo laboratório.
- **Infraestrutura e implantação (6 + 7):** `infra/*` (Caddyfile, Prometheus, alertas, backup/restauro, check) e raiz (`Dockerfile`, `docker-compose.yml`, `pyproject.toml`, `Makefile`, `.env.example`, `.dockerignore`, `.gitignore`, `.github/workflows/ci.yml`) — a SECURITY_REVIEW.md declara explicitamente que estes conteúdos não foram lidos nem verificados.
- **Contratos do escritório 3D:** `docs/contracts/office.schema.json` e `docs/contracts/office.ts` não foram lidos.
- **`scripts/e2e.py`** (4.555 bytes) não foi lido (só `run_simulation.py`).
- **9 `__init__.py` vazios** (pacotes sem conteúdo) contam no total como arquivos existentes mas não lidos em conteúdo — exceto `src/palacio/data/__init__.py`, lido e confirmado vazio. São ficheiros de 0 bytes; a sua não-leitura não esconde lógica.

### Pendências desta frente

1. Consolidar as leituras de conteúdo das outras frentes da Fase 05.2 (W1–W4, W6+) sobre esta mesma tabela e recalcular o percentual — o coordenador deve pedir a cada frente a lista exata de arquivos lidos, com fonte, antes de afirmar cobertura 05.2.
2. Ler os 10 arquivos de API/autenticação e os 9 testes restantes antes de qualquer afirmação sobre rotas, login ou painel — é o maior buraco de cobertura com impacto direto nas conclusões da Fase 05.
3. Nenhuma conclusão da Fase 05 muda com esta auditoria: a cobertura de 59,1% é parcial e documentada, não total. Não afirmar cobertura integral do repositório.

---

*Gerado por script a partir da listagem recursiva da árvore via API do GitHub em 13/12/2026 (110 arquivos, 20 diretórios). Nenhum código do repositório foi executado. Sem resultados financeiros, sem rentabilidade prometida.*
