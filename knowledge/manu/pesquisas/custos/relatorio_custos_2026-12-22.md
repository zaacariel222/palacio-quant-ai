# Custos reais de operação e infraestrutura — Palácio Quant AI

**Autor:** Manu (Analista de Inteligência Externa)  
**Data:** 22/12/2026 — consultas entre 07:46 e 07:58 BRT (10:46 a 10:58 UTC)  
**Escopo:** missão complementar do gestor (custos de corretoras spot disponíveis no Brasil, infraestrutura econômica de 2/4/8 GB, fontes gratuitas de dados, biblioteca estruturada e fiscalização de custos presumidos pelo Claude e pelo Grok).  
**Regras seguidas:** somente fontes oficiais públicas e APIs públicas; nenhum número estimado sem fonte; nenhuma conta aberta, nenhuma transação, nenhum serviço contratado, nenhuma despesa; promoções temporárias separadas do preço permanente/renovação; nada publicado além de dados públicos.

Base estruturada: biblioteca_custos_2026-12-22.json e biblioteca_custos_2026-12-22.csv (130 registros, com os 9 campos obrigatórios: provedor, serviço, custo, moeda, periodicidade, condições, fonte oficial, data da verificação e prazo de validade).

---

## 1. Resumo executivo

- **Taxas spot, nível base (CONFIRMADA):** Binance 0,100% maker / 0,100% taker; Bybit VIP 0 cripto-cripto 0,100% / 0,100%; OKX Brasil usuário regular 0,10% maker / **0,40% taker**; Foxbit Iniciante 0,25% / 0,50%; Mercado Bitcoin faixa inicial 0,30% / 0,70%. A premissa de 0,10% do simulador confere com Binance e Bybit, mas **não** com as corretoras locais nem com o taker da OKX Brasil.
- **Desconto BNB de 25% (CONFIRMADA, condicional):** a tabela oficial da Binance mostra 0,07500% / 0,07500% para usuário regular pagando com BNB. O Claude havia deixado isso como NÃO VERIFICADO.
- **Spread ao vivo (foto única, 07:54 BRT):** BTCUSDT 0,0022 bps (Binance) e 0,0219 bps (Bybit/OKX); pares em BRL bem mais largos: BTCBRL Binance 0,54 bps, btcbrl Foxbit 3,52 bps, BTC-BRL OKX 6,11 bps, BTC-BRL Mercado Bitcoin 46,83 bps.
- **Infraestrutura:** o menor plano de 2 GB verificado custa US$ 10/mês (Vultr) ou € 9,99 (Hetzner CPX12). Em 4 GB, Hetzner CX23 € 5,99 está **indisponível**; a alternativa disponível é CPX22 € 16,99. Na Hostinger, o preço promocional é cerca de metade do preço de renovação (KVM 2: R$ 43,99 promocional contra R$ 77,99 de renovação).
- **Divergência interna do Claude:** documentos posteriores somam ao custo fixo o valor mensal de um domínio de outro projeto do fundador, embora a própria 24-M tenha registrado que esse domínio não serve a produção.

## 2. Missão 1 — Custos de corretoras spot disponíveis no Brasil

| Corretora | Maker base | Taker base | Mínimo de ordem | Saque BRL/Pix | Saque BTC / ETH / USDT | Spread observado (07:54 BRT) | Status |
|---|---|---|---|---|---|---|---|
| Binance | 0,100% | 0,100% | BTCUSDT/ETHUSDT 5 USDT; BTCBRL/ETHBRL/USDTBRL 10 BRL | NÃO VERIFICADO | 0,00002 BTC / 0,00015 ETH (ERC20) / 2 USDT (TRC20), 0,4 (ERC20), 0,01 (BEP20) | BTCUSDT 0,0022 bps; BTCBRL 0,5414 bps; ETHBRL 5,2751 bps | CONFIRMADA (taxas lidas em binance.info, espelho oficial) |
| Bybit | 0,1000% | 0,1000% | BTCUSDT 5 USDT | — | NÃO PUBLICADO SEM LOGIN | BTCUSDT 0,0219 bps | CONFIRMADA |
| OKX Brasil | 0,10% | 0,40% | BTC-USDT mín. 0,00001 BTC | — | 0,000015 BTC / 0,000051 ETH (ERC20) / 2,0 USDT (TRC20), 0,13 (ERC20) | BTC-USDT 0,0219 bps; BTC-BRL 6,1117 bps | CONFIRMADA |
| Mercado Bitcoin | 0,30% | 0,70% | R$ 0,90 (min-cost) | NÃO PUBLICADO (só no app) | 0,00003 BTC / 0,00006 ETH / 0,30 USDT | BTC-BRL 46,8310 bps; ETH-BRL 2,3838 bps; USDT-BRL 19,7110 bps (ticker) | CONFIRMADA |
| Foxbit | 0,25% | 0,50% | btcbrl 0,00000176 BTC | Saque BRL taxa 0 (mín. R$ 10) | 0,00002 BTC / ~0,00000997 ETH / 1 USDT (ERC20), 1,5 (TRC20) | btcbrl 3,5190 bps; ethbrl 0,1193 bps | CONFIRMADA |
| Coinbase Advanced | NÃO PUBLICADO SEM LOGIN | NÃO PUBLICADO SEM LOGIN | — | NÃO VERIFICADO | NÃO VERIFICADO | BTC-USD 0,0022 bps (Coinbase Exchange) | NÃO VERIFICADA |
| Bitso | sem pares BRL na API pública | — | — | — | — | — | CONFIRMADA (não usada como corretora local) |

**Condições e descontos (sem tratar promoção temporária como permanente):**
- Binance: BNB 25% off → 0,075% (condicional a pagar taxas com BNB). VIP 1: 0,090% / 0,100% (≥ 1.000.000 USD em 30 dias e ≥ 5 BNB). Coluna USDC: "Standard / 0,095%".
- Bybit: zona fiat-cripto VIP 0 = 0,2000% taker / 0,1500% maker. Não confirmei se pares BRL entram nessa zona.
- OKX Brasil: VIP 1 = 0,07% / 0,32%. Pares com taxa zero incluem USDC-USDT e BRL1-BRL. O Convert é anunciado "sem taxa de trading e sem slippage", mas o spread da cotação não é publicado.
- Mercado Bitcoin: Negociação Rápida de até 2% até R$ 100, caindo até 0,7% acima de R$ 10.000. **USDT e USDC a 1% "até fevereiro de 2027"** — condição temporária declarada. Pares cripto-cripto têm taxa zero na Experiência Pro. **Anuidade "Serviço de Infraestrutura MB" de R$ 46,80/ano (R$ 3,90/mês)**, com primeira cobrança a partir de 20/12/2026 para contas abertas antes de 19/11/2026.
- Foxbit: VIP 1 (R$ 25 mil a 100 mil em 30 dias) = 0,22% / 0,50%. Cadastro simplificado limita a R$ 5.000/mês em reais e não permite cripto.
- Conversão na Binance: NÃO PUBLICADO SEM LOGIN.

**Fontes e horários:** Binance taxas https://www.binance.info/en/fee/trading (07:50 BRT); exchangeInfo e bookTicker https://api.binance.com/api/v3/ (07:46 e 07:54 BRT); saques Binance https://www.binance.info/bapi/capital/v1/public/capital/getNetworkCoinAll (07:53 BRT); MB https://www.mercadobitcoin.com.br/taxas-contas-limites/ (07:47 BRT) e https://api.mercadobitcoin.net/api/v4/symbols (07:46 BRT); Bybit https://www.bybit.com/en/help-center/article/Trading-Fee-Structure (07:47 BRT); OKX https://www.okx.com/pt-br/fees e endpoint público /v3/users/support/common/fee/fee-table (07:47 BRT), saques /v2/asset/withdraw/fee-amount-infos (07:53 BRT); Foxbit https://foxbit.com.br/taxas-e-limites/ (07:47 BRT) e https://api.foxbit.com.br/rest/v3/currencies (07:53 BRT); Coinbase ajuda oficial lida via cópia arquivada de 03/12/2026 (07:49 BRT).

**Limitações:** spreads são uma única foto, não média; o MB foi medido pelo ticker porque o orderbook respondeu 403; taxas de saque de rede são dinâmicas; binance.com exigiu verificação anti-robô, por isso usei o domínio oficial binance.info.

## 3. Missão 2 — Infraestrutura econômica

| Provedor / plano | RAM | vCPU / disco / banda | Promocional | Permanente / renovação | Backup | Disponibilidade declarada |
|---|---|---|---|---|---|---|
| Hetzner CPX12 | 2 GB | 1 AMD compartilhada, 40 GB NVMe, 20 TB (UE) | — | € 9,99/mês (HEL1); € 11,99 (FSN1/NBG1) | a partir de € 1,098/mês | SLA 99,9% |
| Vultr vc2-1c-2gb | 2 GB | 1 vCPU, 55 GB SSD, 2 TB | — | US$ 10/mês (São Paulo US$ 15) | +20% | não verificado |
| DigitalOcean Basic 2 GiB | 2 GB | 1 vCPU, 50 GiB SSD, 2.000 GiB | — | US$ 12/mês | 20% semanal / 30% diário | SLA 99,99% por Droplet |
| Hostinger | 2 GB | — | — | não oferecido (menor plano tem 4 GB) | — | — |
| Hetzner CX23 (cost-optimized) | 4 GB | 2 vCPU, 40 GB NVMe | — | € 5,99/mês — **indisponível** | idem | SLA 99,9% |
| Hetzner CPX22 | 4 GB | 2 AMD, 80 GB NVMe | — | € 16,99/mês (HEL1); € 19,99 (NBG1) | idem | SLA 99,9% |
| Vultr vc2-2c-4gb | 4 GB | 2 vCPU, 80 GB SSD, 3 TB | — | US$ 20/mês (São Paulo US$ 30) | +20% | não verificado |
| DigitalOcean Basic 4 GiB | 4 GB | 2 vCPU, 80 GiB SSD | — | US$ 24/mês | 20%/30% | SLA 99,99% |
| Hostinger KVM 1 | 4 GB | 1 vCPU, 50 GB NVMe, 4 TB | R$ 29,99/mês (24 meses antecipados) | renovação R$ 59,99/mês (cheio riscado R$ 87,99) | backups semanais grátis | 99,99% (página de tecnologia) |
| Hetzner CX33 | 8 GB | 4 vCPU, 80 GB NVMe | — | € 8,99/mês — **indisponível** | idem | SLA 99,9% |
| Hetzner CPX32 | 8 GB | 4 AMD, 160 GB NVMe | — | € 30,49/mês (HEL1); € 35,99 (NBG1) | idem | SLA 99,9% |
| Hetzner CCX13 (dedicada) | 8 GB | 2 AMD dedicadas, 80 GB NVMe | — | € 36,99/mês (HEL1) | idem | SLA 99,9% |
| Vultr vc2-4c-8gb | 8 GB | 4 vCPU, 160 GB SSD, 4 TB | — | US$ 40/mês (São Paulo US$ 60) | +20% | não verificado |
| DigitalOcean Basic 8 GiB | 8 GB | 4 vCPU, 160 GiB SSD | — | US$ 48/mês | 20%/30% | SLA 99,99% |
| Hostinger KVM 2 | 8 GB | 2 vCPU, 100 GB NVMe, 8 TB | R$ 43,99/mês (24 meses antecipados) | renovação R$ 77,99/mês (cheio riscado R$ 108,99) | backups semanais grátis | 99,99% (página de tecnologia) |
| Contabo Cloud VPS 4 | 8 GB | 4 vCPU, 100 GB SSD, tráfego ilimitado | € 5,76 sem IVA / € 6,40 com IVA "for the first 24 months" | renovação NÃO PUBLICADA | 1 snapshot | 99,9% |
| Oracle Cloud Always Free A1 (ARM) | até 12 GB | 2 OCPU | — | US$ 0 | Object Storage 20 GB grátis | sem SLA de gratuidade; instâncias ociosas podem ser recuperadas |

**Backup externo:** Cloudflare R2 — 10 GB-mês grátis; acima disso US$ 0,015/GB-mês, subindo para US$ 0,0185 em novas assinaturas a partir de 01/01/2027 (existentes até 15/03/2027); saída grátis. Backblaze B2 — primeiros 10 GB grátis; a partir de US$ 6,95/TB/mês; saída grátis até 3x o armazenado. Hetzner Object Storage — € 6,49/mês com 1 TB incluído.

**Monitoramento gratuito:** UptimeRobot Free (50 monitores, 5 min); Better Stack Free (10 monitores e heartbeats); Grafana Cloud Free (10k séries, 14 dias); Healthchecks.io Hobbyist (20 jobs); Prometheus + Node Exporter auto-hospedado (custa RAM/disco da própria VPS).

**Custo mensal efetivo:** na Hostinger, o preço promocional só vale pagando 24 meses antecipados; o custo sustentável é o de renovação. Hetzner informa preços sem IVA. Vultr em São Paulo custa 50% a mais que o preço base. Não converti moedas porque o câmbio não foi fixado como premissa.

**Leitura para o projeto (interpretação, não decisão):** o Claude estimou que 4 GB é viável e 2 GB não é recomendado para a pilha atual. Nessa faixa, as opções disponíveis verificadas ficam entre € 16,99 (Hetzner CPX22) e US$ 24 (DigitalOcean), ou Hostinger KVM 1 a R$ 59,99 na renovação. Qualquer troca é decisão do proprietário.

## 4. Missão 3 — Fontes gratuitas de dados

| Categoria | Fonte | Verificação ao vivo | Licença / limites / histórico |
|---|---|---|---|
| Candles | Binance data-api.binance.vision | HTTP 200; candle BTCUSDT 1h de 2017-08 retornado | sem chave; limites de peso na documentação oficial |
| Candles | Binance Public Data (arquivos) | documentação oficial lida | diários no dia seguinte; mensais na 1ª segunda |
| Candles | CoinGecko Demo | página de preços lida; ping HTTP 200 | 100 chamadas/min, 10.000/mês, atribuição exigida |
| Candles | Yahoo Finance | HTTP 200 | endpoint não documentado oficialmente — PROVÁVEL |
| Notícias | Cointelegraph RSS | HTTP 200, 30 itens | termos do site |
| Notícias | CoinDesk RSS | HTTP 429 (checkpoint anti-robô), 2 tentativas | NÃO VERIFICADA |
| Notícias | SEC e Federal Reserve RSS | HTTP 200 | — |
| Notícias | GDELT DOC 2.0 | HTTP 429 (1 requisição a cada 5 s) | janela de 3 meses segundo anúncio oficial |
| Notícias | CryptoPanic | página sem conteúdo legível | NÃO VERIFICADA |
| Open interest | Binance Futures, Bybit, OKX | HTTP 200 nas três | sem chave; histórico do openInterestHist da Binance é recente |
| Funding | Binance /fapi/v1/fundingRate, Bybit, OKX | HTTP 200 nas três | sem chave |
| Macro | FRED (CSV), BLS v1, BCE, Treasury Fiscal Data | HTTP 200 | FRED DGS10 desde 1962; API FRED exige chave gratuita |
| Fluxos de ETFs | Farside Investors | HTTP 200, último dia 21/12/2026 | HTML sem API; "All rights reserved" |
| Fluxos de ETFs | SoSoValue | HTTP 403 | NÃO VERIFICADA |
| On-chain | Coin Metrics Community (SplyExNtv) | HTTP 200 | Creative Commons; 10 req/6 s por IP; status "flash" |
| On-chain | Blockchain.com, Mempool.space, DefiLlama | HTTP 200 | DefiLlama gratuito com limite de taxa |
| Monitoramento | UptimeRobot, Better Stack, Grafana Cloud, Healthchecks.io | páginas de preços lidas | planos gratuitos com limites acima |

## 5. Missão 5 — Fiscalização de custos presumidos (Claude e Grok)

Branches inspecionadas (somente leitura): claude/integracao-m9-m10-m11 @ f8b14c6, claude/m4-economia @ 07a6942, claude/m5-rentabilidade @ e61e693, claude/m6-orcamento-coletor @ 341d952, claude/hml-custos-execucao @ 6974bcf, grok/knowledge @ 87267f2, grok/global-quant-research @ 52df411, grok/phase12-advanced-research @ 55c6171. O arquivo src/palacio/custos.py é idêntico (blob 1f18abc) nas cinco branches do Claude.

| ID | Tema | Onde (arquivo/linha) | Presumido | Documentado hoje | Classificação |
|---|---|---|---|---|---|
| FIS-01 | Taxa spot | src/palacio/custos.py L13-14 | 0,10%/lado | Binance e Bybit 0,100%/0,100% | CONFERE (só para essas corretoras) |
| FIS-02 | Desconto BNB | research/homologacao/economia/ec_custos.py L14; ECONOMIA_E_EFICIENCIA.md L89 | 0,075% NÃO VERIFICADO | 0,07500% com BNB, condicional | ATUALIZAÇÃO DE STATUS |
| FIS-03 | Slippage/spread | custos.py L14; backtest/engine.py L21; Grok phase09/costs.py L34-36 | 5 bps/lado; meio spread 1 bp | USDT: spreads ≤ 0,07 bps; BRL em corretoras locais: 3,5 a 46,8 bps | CONSERVADOR EM USDT; PODE SER OTIMISTA EM BRL LOCAL |
| FIS-04 | Domínio no custo fixo | ECONOMIA_E_EFICIENCIA.md L11 e L97; GROK_RESEARCH_HANDOFF.md L200; DIAGNOSTICO_FINAL.md L8 | custo fixo documentado = VPS + valor mensal de domínio de outro projeto | docs/fase-24m/CUSTOS.md L15: o domínio somado não serve a produção | DIVERGÊNCIA INTERNA |
| FIS-05 | Renovação da VPS | CUSTOS.md L10; ECONOMIA_E_EFICIENCIA.md L167 | R$ 108,99; renovação NÃO VERIFICADA | KVM 2: renovação R$ 77,99; cheio R$ 108,99 | LACUNA PARCIALMENTE PREENCHIDA |
| FIS-06 | VPS 2/4 GB | ECONOMIA_E_EFICIENCIA.md L15 | NÃO VERIFICADO | ver seção 3 | LACUNA PREENCHIDA |
| FIS-07 | Anuidade MB | não citada | — | R$ 46,80/ano | CUSTO NOVO NÃO MAPEADO |
| FIS-08 | Preços de IA | config/models.yaml L21-22 | Haiku 0,10/0,50; Sonnet 2/10 | igual na página oficial Anthropic | CONFERE |
| FIS-09 | Grok, capital R$ 500 | AUDITORIA_METRICAS_BAIXA_FREQUENCIA.md L30; VIABILIDADE_ECONOMICA.md L6-11 | 0,15%/lado; mínimos podem bloquear | mínimos 5 USDT / 10 BRL / R$ 0,90 | CONFERE COM RESSALVA |
| FIS-10 | Grok, cenários | research/grok/phase09/costs.py L34-36 | 0,10% + 0,05%; adverso 2x | taxa confere | CONFERE |

**Alterações relevantes a notificar:** (1) o desconto BNB agora está confirmado como condicional; (2) a renovação pública do KVM 2 (R$ 77,99) é menor que os R$ 108,99 documentados, mas o valor do contrato atual precisa ser confirmado pelo proprietário; (3) o domínio de outro projeto voltou a ser somado em documentos posteriores à 24-M; (4) a anuidade do MB é um custo novo, aplicável só se o MB for usado.

## 6. Não verificado nesta execução

- Coinbase Advanced maker/taker (exige login) e Pix/saque BRL na Coinbase.
- Taxa de saque BRL/Pix na Binance e no Mercado Bitcoin.
- Taxas de saque on-chain da Bybit (exibidas só na janela de saque).
- Custo/spread do Convert da Binance.
- Preço de renovação da Contabo.
- CoinDesk RSS, CryptoPanic e SoSoValue (bloqueios/limites).
- SLA da Vultr (página respondeu 403).

## 7. Publicação

Arquivos novos em knowledge/manu/pesquisas/custos/ na branch manu/knowledge, com nomes datados. Nenhum registro anterior foi substituído (a pasta não existia antes desta publicação). O inventário knowledge/manu/pesquisas/INVENTARIO_PESQUISAS.json recebeu a entrada RES-MANU-CUSTOS-20261222, mantendo todos os itens existentes.

---
> **Versão sanitizada (privacidade) — 22/12/2026.** Nomes/domínios de outros projetos do fundador e valores/datas contratuais individualizados desses itens foram substituídos por referências anônimas e agregados, por commit novo append-only. O original permanece no histórico Git (não reescrito) e em cópia privada no store. Correção contábil v3 (consumo de IA = `consumo_medido_internamente`; R$ 141,41/mês = `reclassificacao_contabil`, nunca somado à economia potencial) prevalece sobre rótulos desta versão.
