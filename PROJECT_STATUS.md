# Estado do projeto — atualizado em 13/12/2026

Backend oficial na `main` (33cab58). Integração com o frontend do Lovable: branch `integration/lovable-frontend`.
**Dinheiro real: não existe caminho no código. Backend ainda não publicado na internet.**

## Implantação preparada (13/12/2026) — branch `integration/implantacao`
- Um servidor Ubuntu 24.04 com Docker: site (código do Lovable, em Node), API, trabalhador, PostgreSQL, Redis,
  backups e Caddy (HTTPS/WSS) para `quant.` e `api.quant.palaciododigital.com.br`.
- Login: Supabase próprio (`oixtjkcognixmnlqncrr`). Domínio no Lovable exigiria plano pago; não foi contratado.
- Verificado aqui: build do site igual ao da imagem (bun.lock, Node), com o logotipo e os 16 arquivos do Lovable
  copiados e servidos; o site montado aponta só para o Supabase próprio, sem nenhuma chave secreta.
- **Não verificado:** a imagem Docker do site (não há Docker nesta máquina e o CI não tem acesso ao repositório
  privado). Também não verificados: os scripts `deploy/` num Ubuntu real e o login real no Supabase próprio.
- Guia: `docs/IMPLANTACAO.md`. SQL do proprietário: `deploy/proprietario.sql` (testado no PostgreSQL do CI).

## Integração com o frontend do Lovable (13/12/2026)
Teste conjunto local (frontend `b61448e` + este backend, login por servidor de autenticação de teste): agentes, eventos
ao vivo, chat, parada de emergência, reconexão e persistência funcionaram. Incompatibilidades do frontend e o prompt
para o Lovable em `LOVABLE_FINAL_INTEGRATION.md`. Novo: `SUPABASE_JWT_ISSUERS` (Lovable Cloud tem dois endereços).

## Verificado com serviço real (12/12/2026)
- Binance, dados públicos: REST (relógio, 299 candles de 1 h × 5 ativos sem lacunas, preços, livro) e WebSocket.
- API e trabalhador em processos separados: 2 reuniões com dados reais, os 24 agentes e os eventos recebidos ao vivo;
  trabalhador morto à força voltou a operar em 28 s, sem repetir reunião nem mudar a carteira (SQLite local).
- Fear & Greed, blockchain.info, BLS e Treasury responderam. CoinDesk (HTTP 429) e Cointelegraph (DNS) falharam aqui:
  ORACLE ficou sem notícias, e assim foi registrado.

## Coberto só por testes automatizados
- Stop-loss, take profit, liquidação, duplicidade, verificação independente, reconciliação, trava de escritor único.
- Login, papéis, 2FA e sessões, com chaves geradas no teste (nenhum projeto Supabase foi usado).
- IA: autorização, orçamento, modelos por agente (respostas falsas; **nenhuma chamada real, nenhum gasto**).
- PostgreSQL, Redis, Docker Compose, HTTPS/WSS local, reinício e backup: somente no CI do GitHub.

## Quem usa IA
| Tipo | Agentes |
|---|---|
| Podem usar IA (hoje desconectados) | ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS |
| Cálculo, estatística ou regras | os outros 18 |

Sem IA, ORACLE e PULSE usam regras sobre fontes públicas; os do Conselho ficam desconectados e a decisão é WAIT
(ou regras fixas, com `PALACIO_RULES_FALLBACK=1`).

## Depende do proprietário (passo a passo em `docs/IMPLANTACAO.md`)
1. Servidor e DNS para `api.quant.palaciododigital.com.br` (custo a aprovar).
2. Projeto Supabase: URL e papel `proprietario` na primeira conta.
3. Domínio do Lovable para `PALACIO_CORS_ORIGINS`, e teste com o frontend real.
4. Chave de IA, `PALACIO_AI_MAX_DAILY_USD` e autorização no painel, se quiser IA.
5. Revisar os limites de `config/risk_limits.yaml` e decidir sobre o PR para a `main`.

## Próximos passos técnicos
Dias de simulação contínua antes de julgar estratégias; cópia dos backups fora do servidor; envio dos alertas do
Prometheus (hoje só aparecem nele); filtros de lote/tick; escalar a API além de um processo exige limite de chamadas compartilhado.

## Executar
```bash
cp .env.example .env
docker compose up -d --build                         # + --profile publico (HTTPS) · --profile monitor (Prometheus)
docker compose exec worker python -m palacio validate-binance
docker compose exec worker python -m palacio halt    # parada (--liquidate fecha posições; resume retoma)
sh infra/restore.sh backups/ARQUIVO.dump             # restaura um backup
```

## Custo de IA (estimativa da versão anterior, não medida em uso real)
Entrada medida: ~3,7 mil tokens por ciclo em 4 chamadas (caracteres ÷ 4; dados de teste).
Saída suposta: 300–700 tokens por chamada. 2 ativos, candles de 1h (48 ciclos/dia), 30 dias:

| Modelo Claude | US$/mês |
|---|---|
| Haiku 5.5 | 1,40 – 2,55 |
| Sonnet 5.5 | 28 – 51 |
| Opus 5.5 | 56 – 102 |

Preços em <https://platform.claude.com/docs/en/about-claude/pricing>, consultados em 12/12/2026.
Outros provedores não foram estimados. A configuração atual mistura Haiku e Sonnet; o gasto fica limitado pelo
menor valor entre `PALACIO_AI_MAX_DAILY_USD` e o orçamento do painel. Servidor não incluído.
