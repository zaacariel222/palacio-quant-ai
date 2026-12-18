# Os 17 testes ignorados e a suíte completa — resultados reais (Fase 24-Q)

## Ambiente (descartável, local, sem custo, sem produção)
Autorizado pelo fundador (restrito a desenvolvimento/homologação). Nada tocou a VPS, bancos ou credenciais reais; nenhuma conta nem serviço foi contratado; Docker **não** foi usado (não instalado; nenhuma instalação permanente, privilégio administrativo ou alteração do Windows foi necessária).
| Componente | Versão | Como |
|---|---|---|
| Python venv isolado (fora do repositório) | 3.12 | `python -m venv` + `pip install -e ".[server,dev]"` (dependências oficiais do projeto) |
| fastapi / langgraph / psycopg / redis (cliente) / PyJWT / uvicorn | 0.168.3 / 1.3.4 / 3.3.10 / 8.2.1 / 2.15.1 / 0.58.0 | do `pyproject.toml` |
| PostgreSQL descartável | 16.2 (pacote pip `pgserver`, binários embutidos, sem instalação) | pasta temporária, porta de loopback, usuário sem senha só para este teste |
| Redis descartável | 5.0.14.1 (build Windows, zip descompactado em pasta própria) | porta de loopback 63790, sem persistência |
**Diferenças em relação ao CI do repositório:** PostgreSQL 16 (CI usa 17) e Redis 5 (CI usa 7). Resultado no CI real: **NÃO VERIFICADO** daqui.

## Resultado dos 17
Todos os 17 testes antes ignorados **executaram e passaram**. Os 8 módulos que eram ignorados por inteiro (importação) contêm, ao todo, 130 testes: `test_access` 39, `test_fase064_multiusuario` 14, `test_fase10_testnet` 38, `test_fase16_telegram` 9, `test_fase18_19` 11, `test_fase063_agentes` 10, `test_fase24` 4 e `test_service_api` 5 (+ `test_platform` 27, entre eles os 6 de PostgreSQL e os 2 de Redis).
Nenhuma falha legítima apareceu neles: **nenhum código foi corrigido por causa destes testes** e nenhum teste foi removido, enfraquecido ou alterado.
Por que o total passou de 512 para mais: os "17 ignorados" eram **17 itens de ignorar**, mas 8 deles eram módulos inteiros (contêm muitos testes) e o fixture `target` roda cada teste de banco também em PostgreSQL. A meta de "512 testes" era 495 + 17 itens; o número real de testes executáveis com todas as dependências é maior e é o que está abaixo.

## Suíte completa
| Execução | Passaram | Ignorados | Falharam |
|---|---|---|---|
| Fim da 24-O (sem dependências de servidor) | 359 | 17 | 0 |
| 24-P (sem dependências de servidor) | 495 | 17 | 0 |
| **24-P, com todas as dependências, PostgreSQL e Redis** (commit c739404, worktree limpo) | **618** | **0** | **0** |
| **24-Q, mesma configuração** (esta branch) | **748** | **0** | **0** |
Notas de honestidade: (1) uma execução intermediária da 24-Q falhou 1 teste — o guarda de isolamento detectou que o novo pacote `aprimoramento` importava o pacote experimental `mega_brain`; corrigido ampliando a lista do guarda (o guarda continua proibindo qualquer importação *do código oficial*). (2) A execução de 618 foi feita num `git worktree` limpo do commit da 24-P para a contagem não se misturar com arquivos novos.
Evidências brutas: `research/fase24/excelencia_24q/junit_final.xml`, `saida_final.txt`, `junit_512_commit24p.xml`, `saida_512_commit24p.txt`.

## Como reproduzir (nada disto é executado automaticamente)
```powershell
python -m venv venv24q; .\venv24q\Scripts\python.exe -m pip install -e ".[server,dev]" pgserver
# PostgreSQL descartável: pgserver.get_server(<pasta temporária>) imprime a URL; Redis: qualquer servidor local descartável em 127.0.0.1
$env:PALACIO_TEST_DATABASE_URL = "<url do pgserver>"; $env:PALACIO_TEST_REDIS_URL = "redis://127.0.0.1:<porta>/0"
.\venv24q\Scripts\python.exe -m pytest tests -q -rs
```
