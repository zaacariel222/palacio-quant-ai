# Correção Contábil v3 — Palácio Quant AI (22/12/2026)

- **Versão:** `3.0.0` (append-only; v1 `biblioteca_custos_2026-12-22.*` e v2 `biblioteca_custos_v2_2026-12-22.*` / `controladoria_custos_v2_2026-12-22.md` preservadas intactas)
- **Autora:** Manu (Analista de Inteligência Externa)
- **Missão:** Diretriz Mega Brain [t13u] — Missão 1
- **Gerado em:** 22/12/2026, ~08:40 BRT
- **Classificação do documento:** PÚBLICO SANITIZADO — valores contratuais individualizados e nomes de outros projetos do fundador ficam apenas no registro privado.

## 1. Quadro dos 9 conceitos contábeis obrigatórios

| # | Conceito | Valor nesta versão | Situação |
|---|---|---|---|
| 1 | `economia_efetivamente_realizada` | **R$ 0,00** | Nenhuma economia realizada comprovada. Nada foi cancelado ou renegociado com confirmação. |
| 2 | `economia_potencial` | **até R$ 128,98/mês** | Depende de decisões do fundador e de confirmação de valores. **Não somar** com a reclassificação. |
| 3 | `reclassificacao_contabil` | **R$ 141,41/mês** | Agregado de 4 itens de outros projetos do fundador retirados do centro de custo do Palácio Quant AI. **Não é economia**: o caixa do fundador não muda. **Não somar** com economia potencial. |
| 4 | `despesa_contratada` | Infraestrutura principal do Palácio (valor contratual individualizado no registro privado) + domínio `.com.br` da produção (valor NÃO VERIFICADO) | Contrato vigente segundo documentação interna; pagamento do período sem fatura auditada. |
| 5 | `despesa_paga` | **R$ 0,00 confirmado** | Nenhum comprovante de pagamento auditado. |
| 6 | `consumo_medido_internamente` | **US$ 0,6027** | IA Anthropic, tabela `ai_calls`, acumulado 15–18/12/2026. |
| 7 | `cobranca_confirmada_fornecedor` | **US$ 0,00 confirmado em fatura** | Nenhuma fatura de fornecedor auditada até esta versão. |
| 8 | `custo_compartilhado` | Não rateado | Infraestrutura principal compartilhável; ferramenta de edição front-end em plano compartilhado do fundador (valor não verificado). |
| 9 | `custo_incremental` | **R$ 0,00** para módulos absorvidos pela infraestrutura já contratada | Consumo de IA é incremental e variável, mas segue como consumo medido, não pagamento. |

## 2. Correções aplicadas em relação à v2

| ID | Alvo | v2 | v3 | Motivo |
|---|---|---|---|---|
| COR-V3-01 | IA Anthropic US$ 0,6027 (`ai_calls`, 15–18/12/2026) | `preco_efetivamente_pago` | `consumo_medido_internamente` | Não há fatura confirmada pela Anthropic. |
| COR-V3-02 | R$ 141,41/mês de outros projetos | Apresentado junto de "economia" | `reclassificacao_contabil` | Mudança de centro de custo não reduz despesa. |
| COR-V3-03 | até R$ 128,98/mês | "economia identificada" | `economia_potencial` | Depende de decisões do fundador; realizada = R$ 0,00. |
| COR-V3-04 | Itens de outros projetos marcados `preco_efetivamente_pago` | `preco_efetivamente_pago` | `reclassificacao_contabil`, sem pagamento comprovado | Documento interno não equivale a comprovante de pagamento. |
| COR-V3-05 | Detalhamento contratual individualizado | Publicado em v2 | Só no registro privado; versão pública agregada/anonimizada | Auditoria de privacidade (Missão 2). |

## 3. Regra de não soma

`reclassificacao_contabil` (R$ 141,41/mês) **≠** `economia_potencial` (até R$ 128,98/mês). Os valores têm naturezas diferentes e **não podem ser somados** (a soma R$ 270,39 não tem significado contábil).

## 4. Preservação

- 130 registros públicos de mercado preservados integralmente, campo a campo, no JSON e no CSV v3.
- Na seção herdada `fiscalizacao_custos_presumidos_v1`, apenas `FIS-04` foi sanitizado na versão pública (nome/valor de outro projeto); o texto original segue em v1/v2.
- Detalhamento contratual individualizado: registro privado no store do fundador (`custos/privado/`).

## 5. Limitações

- Nenhuma fatura, comprovante ou painel privado foi acessado.
- Economia potencial só vira realizada após decisão do fundador e confirmação documental.
