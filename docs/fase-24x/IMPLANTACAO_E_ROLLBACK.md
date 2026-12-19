# 24-X — Implantação e rollback

Base: `docs/rc1/ROLLBACK_PLAN.md` (pontos de retorno, gatilhos, componentes da 24-K). Aqui só o que muda.
**Nada deve ser publicado antes de 15/01 sem autorização escrita do dono** (o pré-registro congela a janela).
Se o dono quiser publicar antes as correções de parada de emergência (D2 a D5), isso vira **emenda datada** ao
pré-registro: elas mudam o comportamento das carteiras de conta e da Testnet, não a estratégia nem os limites.

## Antes
1. Sombra do núcleo sem defeitos de implementação; suíte completa verde no commit a publicar.
2. Na VPS:
```bash
cd /opt/palacio-quant-ai
DC="docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml -f infra/docker-compose.sombra.yml --profile publico"
git status --short                                   # há alterações locais: preservar
git diff > /root/local-$(date +%Y%m%d).patch
git stash list
$DC exec -T backup sh /backup.sh once
docker tag palacio-quant-ai:latest palacio-quant-ai:antes-24x
docker save palacio-quant-ai:antes-24x | gzip > /var/lib/palacio-24k/rollback/imagem-antes-24x.tar.gz
```
O `.tar.gz` é necessário porque o cron apaga imagens sem uso.

## Publicar 🔒 (entre os minutos :20 e :40)
```bash
git fetch origin
git merge --ff-only origin/main        # só depois do PR aprovado pelo dono; se as alterações locais conflitarem, PARAR
$DC config -q                          # valida os 4 arquivos
$DC build api
$DC up -d api worker telegram
```
`telegram` usa a imagem `palacio-quant-ai`. O `backup-contas` pode continuar na imagem antiga.
O frontend tem processo próprio (`infra/frontend/implantar.sh`) e não muda com este backend.

## Verificar
`/health` 200; `$DC exec -T worker python -m palacio healthcheck`; reunião da hora seguinte; supervisão sem alerta em
15 minutos; SaveFlow respondendo. Acompanhar 24 h e registrar o horário da troca em `docs/fase-24/ACOMPANHAMENTO.md`.

## Voltar 🔒
```bash
docker tag palacio-quant-ai:antes-24x palacio-quant-ai:latest
$DC up -d api worker telegram
```
Se a tag sumiu: `gunzip -c /var/lib/palacio-24k/rollback/imagem-antes-24x.tar.gz | docker load`.

**Não use** `git checkout 82f58e3 -- infra` (nível 2 do plano RC 1.0): apagaria o bloco do SaveFlow no `Caddyfile`.

As correções 24-X não mudam o esquema do banco. Voltar a imagem não exige restaurar dados; as marcas `halt` e
`liquidate` gravadas nas carteiras de conta passam a ser ignoradas ou tratadas como antes pela versão antiga (uma
marca `liquidate` pendente fecharia as posições daquela conta): confira se há parada ativa antes de voltar.
