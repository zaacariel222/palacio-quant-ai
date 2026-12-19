# Ensaio de perda total da VPS (19/12/2026, somente simulação)

Reconstrução numa pasta descartável deste PC, **sem usar a VPS para nada**: código do Git local, frontend do Git,
dados de `%USERPROFILE%\Palacio-backups`, credenciais inventadas na hora. A pasta foi apagada ao fim.
**Docker não existe neste PC:** imagens, Compose, Caddy, Redis, systemd e cron **não foram ensaiados**.

## 1. Resultado

| Item | Resultado |
|---|---|
| Backend no commit de produção `82f58e3` (também no GitHub) | clonado |
| Frontend no commit `b6d9d48` (também no GitHub) | clonado e compilado |
| Modelos 3D | 65 de 65 a partir da branch `muse/3d-assets`; o logo veio de uma pasta que só existe neste PC |
| Banco (dump de 19/12 14:19 UTC) | restaurado; 20 tabelas; cadeia de auditoria íntegra antes e depois de subir a API |
| Contagens | `audit` 683, `events` 16.358, `memory` 5.055, `predictions` 242, `candles` 838, `orders` 0, `fills` 0; iguais às do ensaio anterior |
| Carteiras (pacote de **18/12**) | 4 de 4 íntegras, 4 cadeias íntegras |
| Pesquisa (pacote de **18/12**) | 18 arquivos sem divergência, 2 SQLite íntegros |
| API com `PALACIO_WORKER=0` | 24 agentes, 242 reuniões, carteira do sistema sem posições nem parada, `audit_ok` |
| Saúde | `degraded`, esperado sem trabalhador |
| Frontend em `node .output/server/index.mjs` | página 200 e um modelo 3D 200 |

**Achado que corrige `RECUPERACAO.md`:** este PC **consegue** restaurar o banco. O `pg_restore` 16 local não lê o
formato 1.16 (e o pacote local não traz zlib), então `infra/ensaio_perda_total.py` converte o dump em SQL com um leitor
próprio e aplica no Postgres 16. É um contorno de ensaio: num desastre real use PostgreSQL 17 e `pg_restore`.

Não exercitado: login de usuário real (Supabase), ligação do navegador à API, trabalhador e ciclos, Telegram,
Testnet, IA, trabalhador de pesquisa, HTTPS e domínio.

## 2. O que se perde

Janela de dados neste ensaio: banco ~5 h 30 atrás; carteiras ~26 h; pesquisa ~29 h (cópia de 19/12 interrompida).

| Perda | Consequência | Recuperável? |
|---|---|---|
| `.env` (inclui `PALACIO_CREDENCIAIS_CHAVE`, senhas, token do Telegram, chaves de IA) | credenciais da Testnet guardadas ficam indecifráveis | chaves e senhas recriáveis à mão; o conteúdo cifrado, não |
| Sombra V3, sombra B e sombra do núcleo | invalida a confirmação prospectiva | **não** |
| `sombra.db`, `relatorios_manha/`, laboratório, estratégias, exportações, fase22 | histórico de pesquisa | **não** |
| Dados de mercado das sombras e da pesquisa (~1,3 GB) | o instantâneo usado | baixável em princípio; idêntico não é garantido |
| Units, cron, `/usr/local/bin/palacio-*`, alterações locais de Caddy, compose e `configs.json` | refazer à mão | parcialmente, pelo Git (instalado nunca comparado) |
| Imagens Docker | reconstruir | sim, mas as dependências não têm versões travadas: pode sair diferente |
| SaveFlow | não encontrado nesta VPS (leitura de 19/12); não faz parte desta perda | onde roda: NÃO VERIFICADO |
| Supabase (externo) | não se perde com a VPS | URL e chave publicável constam no Git do frontend (não verificado se são as de produção) |

Dependências externas na reconstrução: registro de imagens, PyPI e npm. No ensaio foram usados pacotes Python e
`node_modules` **já instalados neste PC**; instalação do zero não foi medida.

## 3. Tempo

### Medido (este PC)

| Passo | Segundos |
|---|---|
| Clonar backend / frontend | 4,9 / 3,8 |
| Carteiras / pesquisa | 0,6 / 0,1 |
| Converter dump / `initdb` e partida / restaurar | 0,1 / 5,7 / 1,4 |
| Contagens e cadeia | 3,1 |
| API no ar | 4,7 |
| Total do script | 27,9 |
| Compilar o frontend (com `node_modules` pronto) | 13 |

### Estimado, **não medido** (servidor novo real)

| Passo | Estimativa |
|---|---|
| Decidir e contratar | indeterminado |
| Sistema, Docker, firewall | 15 a 30 min |
| Enviar cópias e `.env`, clonar | 5 a 15 min |
| Construir imagens | 5 a 20 min |
| Restaurar dados | 5 a 10 min |
| systemd, cron, sombras (sem roteiro ensaiado) | 20 a 40 min |
| DNS e conferências | 15 min a algumas horas |
| **Total ativo** | **1 a 2 h com `.env` em mãos**; sem ele, um dia ou mais, com perda definitiva |

## 4. Como repetir

```bash
python infra/ensaio_perda_total.py --backups ~/Palacio-backups --trabalho PASTA_NOVA --repo . --commit 82f58e3 \
    --front-repo ../CLONE_DO_FRONTEND --front-commit b6d9d48
```

Requer `psycopg`, `pgserver` e as dependências `server` do projeto. Com `--manter` ficam só os clones, para compilar o
frontend (`infra/frontend/mapear_modelos.py` e `vite build`, com variáveis `VITE_PALACIO_*` fictícias).
Teste do leitor do dump: `tests/test_ensaio_perda_total.py`.

## 5. O que reduz a perda, sem gasto

1. Guardar o `.env` no gerenciador de senhas do dono.
2. Executar o pacote complementar de `RECUPERACAO.md` §4 (poucos MB; contém segredos, exige autorização).
3. Guardar o logo no repositório.
4. Instalar a cópia de `BACKUP_AUTONOMO.md`.
