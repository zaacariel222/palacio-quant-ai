# Fase 08 — Independência do Lovable Cloud: status (14/12/2026 18:10 UTC)

**Modo:** somente simulação.
- `real_money:false`;
- nenhuma chave paga;
- **publicado em 14/12 ~18:57 UTC com sua autorização**: https://quantraderai.palaciododigital.com.br e https://api.quant.palaciododigital.com.br (evidência em `evidencia/publicacao_https.txt`);
- DNS: só foi criado o registro A `api.quant`; nada mais mudou.

| # | Funcionalidade | Status | Evidência | Pendências / impedimentos |
|---|---|---|---|---|
| 1 | Frontend na VPS | ✅ público (HTTPS) | Contêiner `frontend` (Node/Nitro), healthy, 35 MiB, só em 127.0.0.1:3000. Commits `00b563f`/`eaffbce`, CI verde | — |
| 2 | Dependências do Lovable Cloud | ✅ quase total | O navegador não faz nenhuma requisição a domínios do Lovable. Login, API e WebSocket vão direto ao Supabase oficial e à VPS. O pacote não leva o `.env` do Lovable Cloud | **Logo `palacio-digital-logo.png` (1,3 MB) só existe no CDN do Lovable: 404 na VPS.** Precisa do arquivo. Fontes do Google: dependência externa gratuita mantida |
| 3 | Modelos 3D locais | ✅ | 65/65 servidos pela VPS com HTTP 200, a partir da branch `muse/3d-assets`, com tamanho conferido | — |
| 4 | Autenticação | ✅ | Supabase oficial; conta 1 e conta 2 com papel operador; rotas privadas 200; sem token → 401 | MFA inativo nas duas contas: decisão sua |
| 5 | Carteira por usuário | ✅ estrutural | 2 arquivos SQLite distintos na VPS, um por conta. A API resolve a carteira pelo token. Telas sem duplicidade com o simulador local (frontend `4885c0b`) | Isolamento com ordens reais não demonstrável: 0 ordens, porque sem IA a decisão é WAIT |
| 6 | WebSocket | ✅ | Token válido → `connected` com 24 agentes; token falso e ausência de token → 1008 | Na publicação: WSS pelo proxy (configuração validada) |
| 7 | 24 agentes monitorados | ✅ | 10 reuniões seguidas (14:05 a 18:00 UTC), 0 repetidas, 20/24 ok em todas. Estado horário em `/var/log/palacio-continuidade.log` | 4 de IA desconectados (item 8) |
| 8 | Alternativas gratuitas de IA | ✅ avaliado | `BENCHMARK_MODELOS_LOCAIS.md`: só o qwen2.5 3B é viável (7/8 válidas, ~2 min por chamada), e ele só repete o consenso. Impacto nos serviços: nenhum. Nada ficou instalado | Teste em sombra por 7 dias: aguarda sua aprovação |
| 9 | Memória e recuperação | ✅ | 210 entradas de memória no PostgreSQL. O reinício controlado não perdeu nem duplicou dados (Fase 06.4). `restart: unless-stopped` e `live-restore` | A memória dos 20 agentes não-IA não é lida: proposta na Fase 07 |
| 10 | Pesquisa e simulação 24 h | ⏳ | Trabalhador da VPS com heartbeat ok; fila 16/16 feita; 0 passos repetidos. Rodando desde 14:22 UTC | 24 h completas às 14:22 UTC de 15/12. Resultado prospectivo ainda inconclusivo |
| 11 | HTTPS | ✅ ativo | Caddyfile validado (`Valid configuration`) com os 2 domínios; certificados automáticos (Let's Encrypt, grátis) | Certificados renovam sozinhos |
| 12 | Monitoramento | ✅ | Prometheus interno; consumo a cada 10 min; estado a cada hora; vigia da pesquisa | Sem alerta externo (e-mail ou celular): exigiria um serviço |
| 13 | Backups | ✅ | PostgreSQL diário restaurado em teste. Pesquisa verificada. Carteiras: backup forçado às 18:09 com integridade ok nas 2 contas. Cópia externa para o PC com sha256 (`infra/puxar_backups.ps1`) | Agendar a cópia externa no seu PC |
| 14 | Independência do PC | ✅ | Ciclos, pesquisa e backups rodam só na VPS; o trabalhador local foi encerrado às 14:20 | O beta local ainda roda no PC só para testes; pode ser desligado |

## Registros DNS necessários (painel da Hostinger, zona `palaciododigital.com.br`)

| Tipo | Nome | Valor | TTL | Situação |
|---|---|---|---|---|
| A | `quantraderai` | IP da VPS | 300 | **Já existe** e aponta para a VPS |
| A | `api.quant` | IP da VPS | 300 | Criado em 14/12 |

**Observações**
- Sem AAAA (IPv6) por enquanto, para evitar falhas parciais.
- Não há registros CAA, então o Let's Encrypt pode emitir os certificados.
- Os servidores DNS do domínio principal não mudam.
