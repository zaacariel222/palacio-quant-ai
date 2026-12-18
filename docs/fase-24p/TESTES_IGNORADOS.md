# Testes ignorados — investigação individual (Fase 24-P)

Suíte completa desta execução: **{'ignorado': 17, 'passou': 495}**. Foram investigados os 17 testes ignorados, um por um.

**Causa única:** dependências de servidor e bancos que **não existem nesta máquina** (nenhum `fastapi`, `langgraph`, `redis`, `psycopg`; nenhum PostgreSQL, Redis ou Docker instalado; verificado). O CI do repositório (`.github/workflows/ci.yml`) instala `.[server,dev]`, sobe PostgreSQL 17 e Redis 7 como serviços e **falha se algum teste for ignorado**; portanto estes testes são exercidos lá. Resultado desse CI: **NÃO VERIFICADO** daqui.

| Teste | Motivo registrado | Por que continua ignorado | Como executar |
|---|---|---|---|
| `tests/test_access.py:8` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_fase064_multiusuario.py:10` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_fase10_testnet.py:13` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_fase16_telegram.py:7` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_fase18_19.py:9` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_fase063_agentes.py:198` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_fase24.py:56` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_platform.py:20` (1) | PALACIO_TEST_DATABASE_URL ausente | exige download não autorizado (pacotes PyPI / binários) e instalação local | PostgreSQL 17 descartável (initdb em pasta temporária, porta alta, só 127.0.0.1) + `PALACIO_TEST_DATABASE_URL` |
| `tests/test_platform.py:38` (1) | PALACIO_TEST_DATABASE_URL ausente | exige download não autorizado (pacotes PyPI / binários) e instalação local | PostgreSQL 17 descartável (initdb em pasta temporária, porta alta, só 127.0.0.1) + `PALACIO_TEST_DATABASE_URL` |
| `tests/test_platform.py:48` (1) | PALACIO_TEST_DATABASE_URL ausente | exige download não autorizado (pacotes PyPI / binários) e instalação local | PostgreSQL 17 descartável (initdb em pasta temporária, porta alta, só 127.0.0.1) + `PALACIO_TEST_DATABASE_URL` |
| `tests/test_platform.py:56` (1) | PALACIO_TEST_DATABASE_URL ausente | exige download não autorizado (pacotes PyPI / binários) e instalação local | PostgreSQL 17 descartável (initdb em pasta temporária, porta alta, só 127.0.0.1) + `PALACIO_TEST_DATABASE_URL` |
| `tests/test_platform.py:67` (1) | PALACIO_TEST_DATABASE_URL ausente | exige download não autorizado (pacotes PyPI / binários) e instalação local | PostgreSQL 17 descartável (initdb em pasta temporária, porta alta, só 127.0.0.1) + `PALACIO_TEST_DATABASE_URL` |
| `tests/test_platform.py:74` (1) | PALACIO_TEST_DATABASE_URL ausente | exige download não autorizado (pacotes PyPI / binários) e instalação local | PostgreSQL 17 descartável (initdb em pasta temporária, porta alta, só 127.0.0.1) + `PALACIO_TEST_DATABASE_URL` |
| `tests/test_platform.py:282` (1) | PALACIO_TEST_REDIS_URL ausente | exige download não autorizado (pacotes PyPI / binários) e instalação local | idem + Redis local descartável (porta e pasta temporárias) |
| `tests/test_platform.py:294` (1) | could not import 'redis': No module named 'redis' | exige download não autorizado (pacotes PyPI / binários) e instalação local | idem + Redis local descartável (porta e pasta temporárias) |
| `tests/test_service_api.py:64` (1) | could not import 'fastapi': No module named 'fastapi' | exige download não autorizado (pacotes PyPI / binários) e instalação local | venv de teste com `pip install -e ".[server,dev]"` |
| `tests/test_service_api.py:102` (1) | could not import 'langgraph': No module named 'langgraph' | exige download não autorizado (pacotes PyPI / binários) e instalação local | idem |

## Possibilidade de executá-los localmente (PostgreSQL descartável e isolado)
Viável, **sem tocar na produção**, mas exige DOWNLOADS que não foram autorizados e por isso não foram feitos:
1. `python -m venv` novo + `pip install -e ".[server,dev]"` (fastapi, uvicorn, langgraph, websockets, psycopg[binary], redis, pyjwt[crypto], httpx, pytest).
2. PostgreSQL 17 portátil (binários oficiais, zip): `initdb -D <pasta temporária>`, `pg_ctl -o "-p 55432 -c listen_addresses=127.0.0.1"`; usuário e senha de teste gerados na hora; **nunca** o banco ou credenciais da VPS.
3. Redis opcional (1 teste); sem ele, `test_platform.py:282` e `:294` seguem ignorados.
4. `PALACIO_TEST_DATABASE_URL=postgresql://...@127.0.0.1:55432/postgres` e `pytest tests/test_platform.py`; ao final, `pg_ctl stop` e apagar a pasta (só o processo e a pasta criados pelo próprio teste).
Isolamento: porta de loopback, pasta temporária, esquema por teste (`t_<uuid>`, removido ao final pelo próprio fixture). Pedido de autorização para os downloads está no relatório da fase.
