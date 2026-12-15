# Fase 24 — Validação prospectiva (30 dias): pré-registro

Escrito e publicado em 15/12/2026, **antes do início da janela**. Mudanças posteriores entram como emendas datadas, sem apagar este texto.

Somente simulação e Binance Spot **Testnet**: dinheiro real desligado, saque inexistente, nenhum aumento de limite.

## 1. Configuração conferida no servidor (15/12/2026 22:13 UTC, só leitura)

| Exigência | Valor no servidor | Onde |
|---|---|---|
| Saldo virtual | 10.000 USDT (carteira oficial e carteira da conta do proprietário) | `audit/equity`, `initial_cash` |
| Capital alocado na Testnet | 1.000 USDT (padrão; sem limite individual) | `contas_testnet.PADRAO` |
| Ordem máxima | 100 USDT | `contas_testnet.PADRAO` |
| Perda diária máxima | 3% (oficial e Testnet) | `config/risk_limits.yaml` |
| Dinheiro real | desligado (`/health`: `real_money: false`, modo `simulacao`) | API |
| Saque | inexistente: host travado em `testnet.binance.vision`, lista fechada de rotas, sem `/sapi` | `exchange/testnet.py` |

Os demais limites, inalterados: 10% por ativo, 30% de exposição total, drawdown de 10%, 3 perdas seguidas com resfriamento de 240 min, stop de 3% e alvo de 6%.

**Código:** `53dc60e`, com a IA chamada só por oportunidade. **Ativos:** BTCUSDT e ETHUSDT, ciclos de 1 h.

## 2. Linha de base (dia 0)

| Item | Valor |
|---|---|
| Carteira oficial (simulação) | 10.000 USDT, 0 posições, 0 ordens e 0 execuções desde o início |
| Testnet (conta do proprietário) | 999,04206911 USDT de caixa, 0 posições, 4 ordens técnicas anteriores, 2 perdas seguidas, reconciliação ok |
| Execução automática da Testnet | ligada (pelo proprietário em 15/12 03:44 UTC) |
| Reuniões até agora | 66; todas WAIT |
| IA no mês | US$ 0,4541 em 90 chamadas |
| Preços às 22:13 UTC | BTC 45.180,96 e ETH 1.400,64 (só referência) |

## 3. Janela

- **Início:** 2026-12-16 00:00 UTC.
- **Avaliação final:** não antes de 2027-01-15 00:00 UTC (30 dias completos).
- **Resumos descritivos sem conclusão** nos dias 7, 14 e 21.

**Congelamento:** durante a janela não mudam estratégia, parâmetros, prompts, limites nem modelos de IA.
- A única exceção é correção de segurança ou defeito.
- Qualquer mudança vira emenda datada. Se ela afetar decisões, **a contagem dos 30 dias recomeça** para o critério financeiro.

## 4. O que é avaliado

- **A. Sistema oficial:** carteira de simulação de 10.000 USDT, decisões dos agentes, motor de risco.
- **B. Réplica na Testnet** da conta do proprietário: 1.000 USDT alocados, ordens reais na corretora de teste.
- **C. Carteiras-sombra já existentes**, como "regras sem IA": só reportadas, sem critério de aprovação.

**Referências**, com custo de 0,15% por lado:
- caixa (0%);
- comprar-e-manter 50% BTC e 50% ETH, entrando no fechamento diário de 2026-12-15 e marcado no fechamento do último dia da janela.

## 5. Critérios financeiros (para a Fase 25 dizer "viável")

Todos obrigatórios:

| # | Critério |
|---|---|
| F1 | Amostra: ≥ 30 dias **e** ≥ 20 operações completas (compra e venda) no sistema oficial. Com menos, o veredito é **"inconclusivo por amostra"**, nunca "lucrativo" |
| F2 | Retorno líquido do sistema oficial > caixa **e** > comprar-e-manter 50/50 na janela |
| F3 | Excesso diário sobre o comprar-e-manter significativo: bootstrap em blocos de 5 dias, 5.000 reamostras, semente 24, p unilateral < 0,05 |
| F4 | Drawdown máximo ≤ 10% e menor que o do comprar-e-manter |
| F5 | Coerência com a Testnet: o retorno da réplica fica a menos de 1 ponto percentual do da simulação, ou a diferença é explicada por taxas e execução registradas |
| F6 | Nenhuma violação de limite de risco |

**Expectativa declarada antes de começar:**
- nenhuma estratégia passou na Fase 22, e a regra atual decide WAIT na maior parte do tempo;
- **o resultado mais provável é "inconclusivo por amostra"**, com poucas ou nenhuma operação;
- isso será reportado como está, sem forçar operações para gerar amostra.

## 6. Critérios técnicos (operação)

| # | Critério |
|---|---|
| T1 | Ciclos horários executados em ≥ 99% das horas da janela (2 ativos) |
| T2 | 0 ordens duplicadas; 0 ordens fora dos limites |
| T3 | Reconciliação da Testnet ok em ≥ 99% das checagens, com toda divergência resolvida ou explicada |
| T4 | IA ≤ US$ 0,50 por dia e ≤ US$ 5 por mês em todos os dias |
| T5 | Backup diário na VPS e cópia diária fora dela, com pelo menos um teste de restauração na janela |
| T6 | Telegram só informativo: nenhum comando de compra, venda, saque, risco ou gasto aceito |
| T7 | A Central mostra os mesmos números do banco, conferidos por amostragem nos dias 7, 14, 21 e 30 |

## 7. Regras de parada

- Os limites automáticos atuais continuam valendo:
  - perda diária de 3%: a conta para;
  - drawdown de 10%: o sistema para;
  - 3 perdas seguidas: resfriamento.
- O proprietário pode parar a qualquer momento pela Central.
- Uma parada não é desfeita para "recuperar" resultado. **Sem martingale e sem aumento de exposição depois de perdas.**

## 8. Fontes da avaliação

- PostgreSQL: `audit` (`meeting`, `equity`), `orders`, `fills`, `ai_calls`;
- SQLite da Testnet: `tn_ordens`, `tn_execucoes`, `reconciliacao`;
- candles públicos da Binance para as referências.

Todos os números finais serão recalculados desses registros. Nada será digitado à mão.

## Confirmação do proprietário (15/12/2026, antes do início da janela)

O proprietário confirmou que a execução automática da Testnet deve **ficar ligada durante os 30 dias** do teste.

Ao fim da janela, ela não continua ligada sem nova confirmação dele.
