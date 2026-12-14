# Checklist do proprietário — o que só você pode fazer (Fase 06.3)

Marque cada item ao concluir. Nada desta lista foi feito por mim: são contratações, credenciais, decisões ou ações fora desta máquina.

## Urgente: preservação

- [ ] **Copiar o pacote de preservação para fora deste computador** (disco externo, nuvem própria ou outro equipamento).
  - Arquivo: `C:\Users\rhmen\PalacioQuant\preservacao\palacio-preservacao-20261214T002049Z.tar.gz`
  - Também o `.manifest.json` ao lado.
- [ ] Conferir a cópia: `python research/fase063/preservacao.py verificar <caminho da cópia>`. O SHA-256 deve ser `c971020d5398703e5035b59a2903970a240f077a4100070e46c6b545516d0220`.
- [ ] Gerar um pacote novo antes de desligar ou limpar este computador. O estado prospectivo continua mudando a cada hora em que o trabalhador roda.
  - Comando: `exportar` com as mesmas origens; ver `BACKUP_AND_RECOVERY.md`.
  - Origem: `C:\Users\rhmen\AppData\Local\Temp\claude\s\429343612289\scratchpad\workertest\rt` (pasta temporária).

## Infraestrutura (exige sua autorização específica)

- [ ] Decidir se contrata a VPS (Hostinger KVM 4, Ubuntu 24.04). Nada foi contratado.
- [ ] Na VPS: acesso SSH por chave, firewall (22, 80, 443) e atualizações automáticas. Ver `VPS_INSTALLATION_GUIDE.md`, passo 1.
- [ ] Domínio e DNS apontando para a VPS, para o HTTPS automático do Caddy.
- [ ] Destino da cópia externa diária dos backups (por exemplo, um remoto `rclone` em armazenamento seu). Configure no host, não no repositório.
- [ ] (Opcional) URL de webhook para alertas de indisponibilidade (`PALACIO_ALERTA_WEBHOOK`), em um `.env` na VPS, nunca no Git.

## Variáveis e segredos (só na VPS, nunca no repositório)

- [ ] `.env` do serviço oficial:
  - `POSTGRES_PASSWORD`;
  - `SUPABASE_URL` e as configurações de autenticação da branch `integration/implantacao`;
  - `PALACIO_CORS_ORIGINS` com o domínio do site.
- [ ] `PALACIO_PUBLIC_SOURCES=1` para ligar as fontes públicas dos seis agentes.
- [ ] Não definir nenhuma credencial de corretora. O sistema é só simulação.

## Decisões de produto e pesquisa

- [ ] **SENTINEL do site:** aprovar ou não a classificação proporcional (v2 sem confirmação). Ver `SENTINEL_REVIEW.md`. Ela não está ativada.
- [ ] **`configs.json` da pesquisa prospectiva:** confirmar as 2 regras em observação (tendência 20/50 diária no BTC; regime 200 em 4 h no ETH) ou trocá-las. É escrito por pessoa; nada é promovido sozinho.
- [ ] **Orientação conflitante:** `GROK_CLAUDE_HANDOFF.md` (branch `grok/global-quant-research`) diz "não expandir agentes". A Fase 06.3 pediu o contrário. Diga qual vale daqui em diante.
- [ ] **MULTIVERSE:** aceitar a reclassificação como "redundante para direção" e a função experimental de intervalo de risco no painel, ou pedir outra.

## Revisão e integração (os PRs são abertos por você)

- [ ] Revisar e abrir os PRs na ordem de `REPOSITORY_INTEGRATION_PLAN.md`. O primeiro: `integration/implantacao` ← parte de produção da `research/fase-06-3`.
- [ ] Ligar a CI na branch `grok/global-quant-research` (abrir PR ou renomear para `research/**`). Ela escreve em `src/palacio/quant` e `src/palacio/backtest` sem nunca ter rodado testes.
- [ ] Pedir à Muse que rebaseie `muse/3d-assets` (26 commits atrás da main) e confira a falha anterior em `world.test.ts` (rota do elevador, z final).
- [ ] Pedir à Lovable que ligue o clique do 3D a `fetchAgentCard` e a tela Administração a `fetchOperationsHealth`. Isso só depois que as rotas estiverem no backend implantado.
- [ ] Instalar o `gh` ou consultar a CI do repositório privado do site, que não pude verificar.

## Termos de uso das fontes

Revise os termos de uso para uso contínuo e automatizado:
- [ ] CoinDesk RSS (respondeu HTTP 429 na consulta de 14/12);
- [ ] Cointelegraph RSS;
- [ ] alternative.me;
- [ ] blockchain.info;
- [ ] mempool.space;
- [ ] BLS;
- [ ] Treasury FiscalData;
- [ ] federalreserve.gov;
- [ ] Binance data-api.

O limite diário de consumo do trabalhador é de 2000 requisições, ajustável por `PALACIO_MAX_REQUISICOES_DIA`.
