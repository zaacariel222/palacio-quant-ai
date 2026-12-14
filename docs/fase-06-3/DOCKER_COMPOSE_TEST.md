# Teste do Docker Compose da pesquisa — Fase 06.3b (14/12/2026)

## Ambiente

O teste rodou na **CI do GitHub Actions** do próprio repositório (`ubuntu-latest`, com Docker). Não foi contratada infraestrutura, e nenhuma implantação externa foi feita: a implantação continua dependendo de aprovação separada do proprietário.

- Job: `pesquisa-docker` em `.github/workflows/ci.yml`.
- Script: `research/fase063/deploy/teste_compose.sh`.
- Sobreposição de teste: `docker-compose.teste.yml`, com intervalos curtos.
- Regras usadas: `configs.teste.json`, as duas regras em observação.
- O trabalhador só lê candles públicos, sem credencial.

**Execução com evidência:** run `49193527494`, commit `28c792b`, 14/12/2026 01:43–01:44 UTC. Os três jobs passaram (`test`, `docker` e `pesquisa-docker`).

A evidência fica em dois lugares:
- nas **anotações públicas** do job, legíveis sem login em `GET /repos/zaacariel222/palacio-quant-ai/check-runs/{job}/annotations`;
- no artefato `evidencia-compose-pesquisa`.

Cada teste com evidência vazia ou inválida é reprovado automaticamente.

## Resultado por teste

| Teste | Estado | Evidência |
|---|---|---|
| Inicialização | **passou** | Contêiner saudável e banco com 1 previsão e 9 600 candles. `inicio_ms` gravado |
| Health check | **passou** | Docker `healthy`. O CLI `worker.py --saude` devolveu `saudavel: true`, com 0 falhas em 24 h e consumo não bloqueado |
| Reinício automático | **passou** | O processo do trabalhador levou SIGKILL. `RestartCount` foi de 0 para 1 e o contêiner voltou a ficar saudável. A previsão 1 continuou com o mesmo id e o mesmo hash (`63484427a6ad`), e os candles foram de 9 600 para 19 200 |
| Persistência (`down` sem `-v`, depois `up`) | **passou** | Mesmo `inicio_ms`. Previsões [1, 2] com hashes idênticos antes e depois. Candles: 19 200 = 19 200 |
| Retomada sem duplicação | **passou** | 0 previsões duplicadas em (config, alvo). 0 horas processadas mais de uma vez. 2 detalhes para 2 previsões |
| Backup | **passou** | `palacio-preservacao-20261214T014353Z.tar.gz`, verificado como `íntegro`, 11 arquivos |
| Vigia | **passou** | `vigia.json`: `estado: ok`, `saudavel: true` |

## Problemas encontrados e corrigidos nesta etapa (registrados, não escondidos)

1. **A primeira execução verde não provava o suficiente** (run `49193012903`). O script aceitava evidência vazia.
2. **O health check fica saudável cedo demais.** Na run `49193333196`, já com a regra mais rígida, o teste de inicialização **falhou**. O health check dá `healthy` logo no início (`estado: iniciado`), antes de carregar os candles. Por isso o reinício e a persistência estavam comparando um banco vazio.
3. **Correção:** os testes agora esperam previsões e candles reais antes de derrubar o processo e comparam o estado de antes com o de depois.
4. **Backups em volume nomeado.** Os backups passaram de pasta do host para **volume nomeado**, porque o usuário sem privilégio da imagem (uid 10001) talvez não conseguisse gravar numa pasta criada pelo root.

## Limites (o que este teste não cobre)

- **Duração.** O teste durou cerca de 1 minuto. Nenhuma hora completa foi liquidada dentro dele (`passos = 0`).
- **Retomada ao longo de horas.** Ela foi observada no trabalhador local em execução contínua desde 13/12 22:52 UTC, com reinício às 01:31 UTC de 14/12. As 4 previsões ficaram preservadas e não houve hora duplicada. Ver `FORWARD_TESTING_STATUS.md`.
- **Ambiente.** A CI não é a VPS. Rede, disco e reinício da máquina inteira só serão testados numa implantação autorizada.
