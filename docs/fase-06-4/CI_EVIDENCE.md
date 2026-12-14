# Evidência de CI — separada da disponibilidade medida (Fase 06.4)

**O CI prova que o código sobe, reinicia e retoma num ambiente descartável do GitHub. Não prova disponibilidade contínua.**

A disponibilidade medida no ambiente persistente da beta está em `BETA_ENVIRONMENT.md`.

## Run 49193527494 (anexado como evidência de CI)

| Campo | Valor |
|---|---|
| URL | https://github.com/zaacariel222/palacio-quant-ai/actions/runs/49193527494 |
| Branch / commit | `research/fase-06-3` @ `28c792be48ecfdb36ab265f4fa7f51ea70760849` |
| Evento | push, tentativa 1 |
| Início / fim | 2026-12-14T01:42:59Z / 01:44:15Z |
| Conclusão | **success** |

**Jobs:**
- `test`: pytest com PostgreSQL e Redis reais. Inclui o passo "Nenhum teste pode ser pulado aqui". Resultado: success.
- `docker`: API, trabalhador, PostgreSQL e Redis em conjunto. Resultado: success.
- `pesquisa-docker`: resultado success.

**Anotações públicas do job `pesquisa-docker` (check-run 151334043815), todas "passou":**

| Teste | Em (UTC) | Evidência resumida |
|---|---|---|
| inicializacao | 01:43:32 | 1 previsão, 0 duplicadas, 9 600 candles |
| health_check | 01:43:32 | Docker "healthy"; CLI estado "iniciado" |
| reinicio_automatico | 01:43:41 | restart_count de 0 para 1 |
| persistencia | 01:43:59 | Mesmo `inicio_ms` e mesmos ids e hashes de previsão antes e depois |
| retomada_sem_duplicacao | 01:43:59 | Previsões 1 e 2 (hashes 63484427a6ad, 6f60a89ac89c); 0 duplicadas; 0 horas processadas mais de uma vez |
| backup | 01:43:59 | Pacote íntegro, 11 arquivos |
| vigia | 01:43:59 | Saudável; 0 falhas em 24 h; consumo de rede 4,1 MB |

**Artefato `evidencia-compose-pesquisa`:**
- id 16708684175;
- 751 bytes;
- `sha256:8c29ecd705a1a6946da786bd89dde969d85a2e794cd4f233f592fc30e757a1d1`;
- não expirado.

**Limite: o conteúdo do artefato não foi aberto.** O download exige autenticação no GitHub (HTTP 401 sem credencial), e não há `gh` nesta máquina. O que foi conferido:
- os metadados e o digest acima;
- as anotações que o próprio job publica a partir do mesmo arquivo de evidência.

**Aviso da plataforma:** Node.js 20 está obsoleto nas actions `checkout`, `setup-python` e `upload-artifact`. É só um aviso; não afetou o resultado.

## CI da branch desta fase (`research/fase-06-4`)

| Run | Commit | Conclusão |
|---|---|---|
| 49200976716 | e004b7a | success |
| 49201340940 | d0fd010 | success |
| 49202593744 | 93022e2 | success (inclui os 8 testes de carteira por conta; esses rodam com banco local SQLite — com PostgreSQL a carteira por conta falha fechada) |
