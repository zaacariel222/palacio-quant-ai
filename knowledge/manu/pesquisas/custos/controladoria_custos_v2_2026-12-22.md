# Controladoria de Custos v2 — Palácio Quant AI (22/12/2026)

- **Versão:** `2.0.0` (append-only; `biblioteca_custos_2026-12-22.json` v1 preservada intacta)
- **Autora:** Manu (Analista de Inteligência Externa)
- **Data/Hora:** 22/12/2026, 08:23 BRT
- **Regra de alocação:** Custos de outros projetos do fundador (4 itens anônimos A–D, identificados apenas no registro privado) **não** são atribuídos ao Palácio Quant AI.

> **Versão sanitizada (privacidade) — 22/12/2026.** Nomes/domínios de outros projetos do fundador e valores/datas contratuais individualizados desses itens foram substituídos por referências anônimas e agregados, por commit novo append-only. O original permanece no histórico Git (não reescrito) e em cópia privada no store. Correção contábil v3 (consumo de IA = `consumo_medido_internamente`; R$ 141,41/mês = `reclassificacao_contabil`, nunca somado à economia potencial) prevalece sobre rótulos desta versão.


## 1. Resumo da Taxonomia Obrigatória (10 Tipos de Custo)

| Tipo de Custo | Nos 130 Registros de Mercado | No Inventário do Fundador (12 itens) | Total |
|---|---:|---:|---:|
| `preco_promocional` | 5 | 0 | 5 |
| `preco_renovacao` | 2 | 1 | 3 |
| `preco_contratual` | 0 | 4 | 4 |
| `preco_publico` | 73 | 0 | 73 |
| `preco_sujeito_a_condicoes` | 26 | 1 | 27 |
| `preco_efetivamente_pago` | 0 | 1 | 1 |
| `custo_compartilhado` | 0 | 1 | 1 |
| `custo_incremental` | 0 | 2 | 2 |
| `custo_estimado` | 15 | 1 | 16 |
| `custo_nao_verificado` | 9 | 1 | 10 |

## 2. Separação de Escopo — Recursos Já Contratados/Ativos do Fundador

Fonte auditada: `docs/fase-24m/CUSTOS.md` e `docs/fase-24t/CUSTO_REAL.md` (`origin/claude/controladoria-financeira`).

| ID | Item | Valor | Classificação Principal | Escopo de Alocação | Status |
|---|---|---|---|---|---|
| FUND-01 | VPS Hostinger KVM 2 (2 vCPU, 7,9 GB RAM) | valor contratual documentado internamente (registro privado); mensal | `preco_contratual` | `PALACIO_QUANT_AI` | CONFIRMADA |
| FUND-02 | IA Anthropic (Haiku + Sonnet) — consumo medido 15–18/12/2026 | 0,6027 USD (acumulado 4 dias (15–18/12/2026)) | `preco_efetivamente_pago` | `PALACIO_QUANT_AI` | CONFIRMADA |
| FUND-03 | IA Anthropic — projeção mensal em regime (teto US$ 5,00/mês) | 1,50 a 2,70 (regime 16–17/12) / até 4,50 (média 15–18/12) USD (mensal) | `custo_estimado` | `PALACIO_QUANT_AI` | CONFIRMADA |
| FUND-04 | PostgreSQL em contêiner dentro da VPS Hostinger KVM 2 | 0,00 BRL (mensal) | `custo_incremental` | `PALACIO_QUANT_AI` | CONFIRMADA |
| FUND-05 | Supabase (plano free — projeto palacio-quant-ai) | 0,00 USD (mensal) | `preco_sujeito_a_condicoes` | `PALACIO_QUANT_AI` | PROVAVEL |
| FUND-06 | Domínio .com.br da produção (API e site) | NÃO VERIFICADO BRL (anual) | `custo_nao_verificado` | `PALACIO_QUANT_AI` | NAO_VERIFICADA |
| FUND-07 | Editor front-end Lovable | NÃO VERIFICADO USD (mensal) | `custo_compartilhado` | `COMPARTILHADO_FUNDADOR` | NAO_VERIFICADA |
| FUND-08 | Auxiliares gratuitos ativos (Telegram, Binance API pública, RSS, GitHub/Actions) | 0,00 BRL (mensal) | `custo_incremental` | `PALACIO_QUANT_AI` | CONFIRMADA |
| FUND-09 | Item de outro projeto do fundador — anônimo A | registro privado | `preco_contratual` | `OUTRO_PROJETO_NAO_ALOCAR` | CONFIRMADA |
| FUND-10 | Item de outro projeto do fundador — anônimo B | registro privado | `preco_contratual` | `OUTRO_PROJETO_NAO_ALOCAR` | CONFIRMADA |
| FUND-11 | Item de outro projeto do fundador — anônimo C | registro privado | `preco_contratual` | `OUTRO_PROJETO_NAO_ALOCAR` | CONFIRMADA |
| FUND-12 | Item de outro projeto do fundador — anônimo D | registro privado | `preco_renovacao` | `OUTRO_PROJETO_NAO_ALOCAR` | CONFIRMADA |

### Custo Comprovado do Palácio Quant AI vs. Custos Excluídos de Outros Projetos
- **Custo fixo contratual atribuível ao Palácio (compartilhável na VPS):** VPS Hostinger KVM 2 (valor contratual documentado internamente; vencimento e condição de renovação no registro privado; preço público atual de renovação = `R$ 77,99/mês`, sujeito a confirmação no painel) + domínio `.com.br` da produção (`custo_nao_verificado`).
- **Custo variável incremental da operação (IA Anthropic):** `US$ 0,6027` medidos internamente em 15–18/12/2026 (rótulo v2 `preco_efetivamente_pago`, corrigido na v3 para `consumo_medido_internamente` — sem fatura confirmada); estimativa em regime `US$ 1,50–2,70/mês` (ou até `US$ 4,50/mês` na média de 4 dias; teto `US$ 5,00/mês`).
- **Custos EXCLUÍDOS do Palácio Quant AI (`OUTRO_PROJETO_NAO_ALOCAR`):** 4 itens anônimos de outros projetos do fundador (A–D; nomes e valores individualizados no registro privado) — totalizando **R$ 141,41/mês** de `reclassificacao_contabil`, que **não** pertencem ao Palácio Quant AI e **não** são economia.

## 3. Oportunidades de Economia Usando Recursos Já Contratados (Sem Contratar Novos Serviços)

| ID | Ação | Economia Estimada | Custo Incremental | Autorização | Prazo |
|---|---|---|---|---|---|
| ECO-01 | Avaliar desligamento da renovação automática do item anônimo D (outro projeto) antes do próximo vencimento, se não usado por outro projeto | Economia potencial; valor individualizado no registro privado | R$ 0,00 | Sim (Fundador) | Antes de 14/01/2027 |
| ECO-02 | Confirmar não renovação do item anônimo C (outro projeto; já sem renovação automática) | Economia potencial; valor individualizado no registro privado | R$ 0,00 | Não (operacional) | 14/01/2027 |
| ECO-03 | Remover o item anônimo A (domínio de outro projeto) do centro de custo do Palácio Quant AI e avaliar não renovação futura | Reclassificação contábil (não é economia) + eventual economia futura; valores individualizados no registro privado | R$ 0,00 | Sim (Fundador) | Correção contábil imediata; renovação futura (data no registro privado) |
| ECO-04 | Absorver novos módulos (coletor passivo de spread/depth, backups locais + sync gratuito, monitoramento self-hosted) na VPS Hostinger KVM 2 já contratada (7,9 GB RAM, 2 vCPU) | Evita contratação de VPS extra (US$ 10–17/mês = R$ 57–97/mês) e APIs pagas de dados | R$ 0,00 | Não (operacional) | Contínuo (respeitando teto de RAM/CPU da KVM 2) |
| ECO-05 | Verificar renovação da Hostinger KVM 2 frente à tabela pública atual (R$ 77,99/mês vs. R$ 108,99/mês documentados) | Até R$ 31,00/mês (R$ 372,00/ano) se renovável no preço público atual | R$ 0,00 | Sim (Fundador) | Antes de 14/01/2027 (vence sem renovação automática) |
| ECO-06 | Otimizar chamadas de IA Anthropic (triagem por regras sem notícia nova + consolidar BTC/ETH no ORACLE + avaliar Haiku vs. Sonnet após experimentos autorizados) | Redução potencial de 31%–65% nos tokens do ORACLE e até ~90% se Sonnet for substituído após validação científica | R$ 0,00 (apenas após validação experimental autorizada) | Sim (Fundador) | Após encerramento do teste oficial / validação E1 |
| ECO-07 | Usar exclusivamente fontes públicas gratuitas validadas (data-api.binance.vision, data.binance.vision, OKX/Bybit/MB/Foxbit public APIs, Coin Metrics Community, FRED, BLS, RSS oficiais, GitHub Actions em repo público) | Evita assinaturas pagas de dados de mercado/on-chain (US$ 29–299/mês) | R$ 0,00 | Não (operacional) | Imediato / contínuo |

## 4. Limitações e Itens Não Verificados
- Nenhuma contratação, cancelamento ou acesso a painel privado foi realizado.
- Permanecem como `custo_nao_verificado`: domínio `.com.br` da produção, plano Lovable, valor contratual de renovação da KVM 2 no painel do fundador, e os itens sem divulgação pública (taxas Coinbase sem login, Pix Binance/MB, saques Bybit, renovação Contabo, SLA Vultr).
