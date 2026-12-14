# Guia de instalação na VPS — Fase 06.3

Alvo planejado: Hostinger VPS KVM 4, Ubuntu 24.04, Docker Compose, PostgreSQL, Redis, FastAPI, WebSocket, Supabase Auth.

**Nada disto foi executado.** A contratação e a implantação externa dependem de autorização específica do proprietário. Todos os comandos abaixo são para o proprietário rodar na VPS dele.

## 0. Antes de começar

- Tenha a VPS com Ubuntu 24.04 e acesso SSH por chave. Desative o login por senha.
- Tenha o pacote de preservação mais recente **copiado para fora do computador** (ver `BACKUP_AND_RECOVERY.md`).
- Não coloque credencial de corretora em lugar nenhum: o sistema é só simulação.

## 1. Sistema base

```bash
sudo apt update && sudo apt -y upgrade
sudo apt -y install ca-certificates curl git ufw unattended-upgrades
sudo ufw default deny incoming && sudo ufw allow OpenSSH && sudo ufw allow 80,443/tcp && sudo ufw enable
# Docker oficial (docs.docker.com/engine/install/ubuntu)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"   # sair e entrar de novo
```

## 2. Código

```bash
sudo mkdir -p /opt/palacio && sudo chown "$USER" /opt/palacio && cd /opt/palacio
git clone https://github.com/zaacariel222/palacio-quant-ai.git . 
git checkout research/fase-06-3          # ou a branch que o proprietário aprovar depois da revisão
```

## 3. Serviço oficial (API, trabalhador do escritório, PostgreSQL, Redis, Caddy)

Os arquivos ficam na branch `integration/implantacao`: `docker-compose.yml`, `deploy/instalar.sh`, `deploy/conferir-env.sh` e `docs/IMPLANTACAO.md`. Siga o `docs/IMPLANTACAO.md` dessa branch. Em resumo:
1. `cp .env.example .env` e preencha `POSTGRES_PASSWORD`, `SUPABASE_URL`, `PALACIO_CORS_ORIGINS` e o domínio do Caddy;
2. `PALACIO_PUBLIC_SOURCES=1` liga as fontes públicas dos seis agentes;
3. `bash deploy/conferir-env.sh`;
4. `docker compose --profile publico up -d --build`.

As rotas novas da 06.3 (`/api/sources`, `/api/agents/{id}/card`, `/api/operations/health`) só existem depois que a branch `research/fase-06-3` for integrada à de implantação. Ver `REPOSITORY_INTEGRATION_PLAN.md`.

## 4. Trabalhador de pesquisa prospectiva

```bash
cd /opt/palacio
# 4.1 restaurar o estado preservado (recusa volume não vazio; verifica hashes antes)
bash research/fase063/deploy/restaurar_na_vps.sh /caminho/palacio-preservacao-AAAAMMDDTHHMMSSZ.tar.gz
# 4.2 (opcional) alerta de indisponibilidade — URL de webhook do próprio proprietário
echo 'PALACIO_ALERTA_WEBHOOK=https://...' > research/fase063/deploy/.env
# 4.3 subir
PALACIO_VERSAO=$(git rev-parse --short HEAD) docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml up -d --build
# 4.4 conferir
docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml ps
docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml exec trabalhador python research/fase06/ops/worker.py --saude
```

O que o Compose sobe:
- `trabalhador`: reinício automático, verificação de saúde a cada 10 min, sistema de arquivos somente leitura, 1 GB de RAM;
- `backup`: diário, retém 14;
- `vigia`: alerta quando cai e quando volta.

`configs.json` continua sendo escrito **por pessoa**. O restaurador copia o arquivo preservado com as 2 regras em observação. Nenhuma estratégia é promovida automaticamente.

## 5. Depois de subir

- `docker compose ... logs -f trabalhador`: a primeira linha deve ser `inicio` e, na hora seguinte, `hora_processada`.
- Em até 2 h, `--saude` deve devolver `"saudavel": true`.
- Os backups ficam no volume `backups`. Para tirar uma cópia: `docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml cp backup:/dados/backups ./copia-backups` e depois leve para fora da VPS (rclone, storage próprio etc.). Ver o checklist.

## Recursos estimados (não medidos em VPS)

Trabalhador: cerca de 400 dias de candles de 1 h para 2 ativos em SQLite (≈19 mil linhas, alguns MB) e processamento de segundos por hora nos ensaios locais. Memória e CPU **não foram medidas**; o Compose limita o trabalhador a 1 GB e 1 CPU.
