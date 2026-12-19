# 24-X — Plano de recuperação de desastres (somente simulação)

**Estado: plano não ensaiado.** Só a restauração do banco foi provada (17/12, em Postgres descartável).
Referências: `docs/fase-06-3/BACKUP_AND_RECOVERY.md` (pesquisa), `docs/rc1/ROLLBACK_PLAN.md`, `docs/IMPLANTACAO.md`.

## Perda aceitável e tempo (estimativas, não medidas)
Banco e carteiras: até 24 h de dados, **se** a cópia externa diária estiver rodando; sem ela, perda total.
Reconstrução em servidor novo: algumas horas, mais a propagação de DNS.

## Cenários
| Cenário | Primeira ação | Recuperação |
|---|---|---|
| Contêiner caiu | `docker ps`, `$DC logs --tail 50 <serviço>` | 🔒 `$DC up -d <serviço>` |
| Banco corrompido | 🔒 `$DC stop api worker telegram` | §A |
| Carteiras de conta corrompidas | 🔒 `$DC stop api worker telegram backup-contas` | §B |
| Disco cheio | `df -h /`, `docker system df` | liberar só o que for comprovadamente cache; nunca volumes |
| VPS perdida ou expirada | não recriar por cima | §C |
| Chave vazada | revogar no console do provedor | trocar no `.env` 🔒 e `$DC up -d` |

(`$DC` está em `MANUAL_DE_OPERACAO.md` §1.)

## A. Banco
```bash
$DC stop telegram                       # restore.sh para só api e worker
sh infra/restore.sh backups/palacio-AAAAMMDDTHHMMSSZ.dump     # 🔒 substitui os dados
$DC start telegram
$DC exec -T worker python -m palacio healthcheck
```

## B. Carteiras de conta (cópia em pasta nova, sem sobrescrever)
```bash
$DC run --rm --no-deps -v "$PWD/backups/contas:/pacotes:ro" api \
  python -m palacio.backup_contas restaurar /pacotes/contas-AAAAMMDDTHHMMSSZ.tar.gz /app/data/contas-restaurado
$DC run --rm --no-deps api sh -c 'mv /app/data/contas /app/data/contas.antes && mv /app/data/contas-restaurado /app/data/contas'
$DC up -d api worker telegram backup-contas
```

## C. Servidor novo
1. Contratar servidor é decisão e gasto do dono.
2. Ubuntu 24.04, Docker, `ufw` (22, 80, 443): `docs/IMPLANTACAO.md` §2.
3. `git clone` em `/opt/palacio-quant-ai` e `git checkout 82f58e3`.
4. Extrair o pacote completo (`BACKUP_EXTERNO.md` §2): `.env` (modo 600), `infra/`, `frontend-build/`, `/var/lib/palacio-*`, cron e systemd. Preservar donos (`tar -xzpf`, como root).
5. O `Caddyfile` restaurado cita o SaveFlow: restaurar o SaveFlow à parte ou remover o bloco e a rede `saveflow_edge`.
6. `$DC up -d postgres redis`, restaurar o dump (`pg_restore` como em `infra/restore.sh`), restaurar carteiras (§B), `$DC up -d --build`.
7. Apontar o DNS (dono) e conferir `/health`, login, Central, auditoria (`chain_ok`) e reunião da hora seguinte.
8. `systemctl daemon-reload` e reativar os timers `palacio-*`. Pesquisa: `research/fase063/deploy/docker-compose.pesquisa.yml`; laboratório: `research/fase11/docker-compose.laboratorio.yml`.
9. **Registrar a lacuna.** Horas sem ciclo contam contra o critério T1 (≥ 99%) do teste oficial; não preencher nem reexecutar.
