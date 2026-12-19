# 24-X — Manual de operação (somente simulação)

Complementa `docs/rc1/OPERATIONS_MANUAL.md` (mapa do sistema, rotina diária, alertas e timers continuam válidos).
🔒 = altera o sistema; só com o dono ou com autorização dele.

## 0. Erratas do manual RC 1.0
- O botão **"PARAR SISTEMA"** do topo **não para o backend** (defeito D1).
- Não existe `POST /api/parada-emergencia`. A parada do sistema é `POST /api/risk/emergency-stop` (tela **Risco**).
- As rotas de ordens e execuções da Testnet são `/api/binance-testnet/ordens` e `/execucoes`.
- `backups/contas/*.tar.gz` **não é cifrado** como um todo (só as credenciais dentro dele). Trate como sigiloso.
- "Retomar" pela tela existe só para a Testnet. O sistema só é retomado no servidor.

## 1. Comando base na VPS
A produção é montada com quatro arquivos. Use sempre:
```bash
cd /opt/palacio-quant-ai
DC="docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml -f infra/docker-compose.sombra.yml --profile publico"
```

## 2. Consultas (só leitura)
```bash
curl -s http://127.0.0.1:8000/health
docker ps --format '{{.Names}} {{.Status}}'
$DC exec -T worker python -m palacio healthcheck
$DC logs --tail 50 worker
cat /var/lib/palacio-24k/supervisao/estado.json /var/lib/palacio-monitor/estado.json
systemctl list-timers --no-pager | grep palacio
ls -lt backups | head; ls -lt backups/contas | head
```

## 3. Parada de emergência
1. 🔒 `$DC exec worker python -m palacio halt` (acrescente `--liquidate` para fechar posições simuladas).
2. 🔒 Na tela da Testnet da conta, acione a parada da conta (na versão instalada a parada do sistema não a alcança).
3. Confira: `$DC logs --tail 20 worker` e a tela **Risco** ("Parado").

Versão instalada: ver o fim de `DEFEITOS_EM_PRODUCAO.md`. Com a branch 24-X publicada, o passo 1 passa a bloquear
compras também nas carteiras de conta e na Testnet, e `--liquidate` alcança as carteiras de conta (a Testnet continua
liquidando só pela parada da própria conta).

**Retomar** 🔒 `$DC exec worker python -m palacio resume`, só depois de entender a causa.

## 4. Reiniciar um serviço
🔒 `$DC up -d <api|worker|telegram|frontend|proxy>`. O `proxy` também atende o SaveFlow (projeto separado) e precisa da
rede externa `saveflow_edge`.

## 5. Datas que não podem passar
| Quando | O quê | Quem |
|---|---|---|
| já, diariamente | Cópia externa (`BACKUP_EXTERNO.md`) | dono |
| dias 22/12, 29/12, 05/01 | Conferência da Central com o banco (critério T7) | engenharia |
| **até 13/01** | Renovar a VPS (vence 14/01 13:24 UTC, sem renovação automática); depois atualizar `VPS_VENCE` em `/var/lib/palacio-24k/codigo/infra/supervisao/supervisao.py` | dono |
| fim de 14/01 | Fim da janela de 30 dias | — |
| 15/01 | Desligar a execução automática da Testnet, salvo nova confirmação; avaliação | dono |

## 6. Nunca
Dinheiro real; chaves no terminal ou em arquivos versionados; aumentar limites ou orçamento; `docker compose down -v`;
`docker volume rm`; alterar sombra V3, B, experimento A/E ou código congelado; `git checkout`/`reset` na pasta de
produção sem antes salvar as alterações locais (`git diff > /root/local-AAAAMMDD.patch`).
