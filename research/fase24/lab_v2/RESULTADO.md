# Fase 24-C — Laboratório V2: resultado da confirmação (avaliada uma única vez)

**Decisão: WAIT — nenhuma das 7 famílias aprovada.** Nada vai para a Quant Arena.
Isso confirma a expectativa declarada no pré-registro (5f3e8a2): "nenhuma família aprovada, ou no máximo uma".

## 1. O que foi implementado
- Pré-registro (5f3e8a2) antes de qualquer dado; emenda 1 com detalhes de implementação e validação sintética (f38b906).
- Download 4 h de 323 pares (universo da Fase 22, incluindo 113 descontinuados), 2019-01-01 → 2026-12-16 exclusivo, fonte pública data-api.binance.vision; `MANIFESTO_4h.json` com sha256 por arquivo (sha256 do manifesto: `d5b09c76…41cc`).
- Desenvolvimento walk-forward 2019–2022 → `ESCOLHAS.json`, **congelado em commit (68ffabd) antes da confirmação**.
- Confirmação 2023-01-01 → 2026-12-15, executada uma vez, em contêiner sem rede (`--network none`), na VPS, isolada da operação oficial.

## 2. Evidência
- `ESCOLHAS.json` (commit 68ffabd, gerado 2026-12-16 15:41 UTC).
- `CONFIRMACAO.json` (gerado 2026-12-16 16:18 UTC), neste diretório.
- 314 ativos avaliados; 9 excluídos pela regra de defeito pré-registrada (BNX, COCOS, DREP, LUNA, OM, QUICK, RIF, SUN, VIDT).
- Ativos já examinados (BTC, ETH, SOL, BNB, XRP, ADA) fora da confirmação, como pré-registrado.

## 3. Resultados financeiros (confirmação 2023–2026, líquidos de 0,15% por lado)

| Família | Configuração congelada | Retorno líquido | Queda máx. | Operações | Acerto | PF | Expectativa/op | Custo em dobro |
|---|---|---|---|---|---|---|---|---|
| Referência comprar e manter (pesos iguais) | — | −28,45% | −89,36% | — | — | — | — | — |
| Referência caixa | — | 0% | 0% | — | — | — | — | — |
| F1 tendência | Donchian 120 | −99,22% | −99,51% | 825 | 22,8% | 0,65 | −5,09% | −99,39% |
| F2 reversão | z 1,5 | −93,52% | −94,86% | 7131 | 54,0% | 0,85 | −0,32% | −99,24% |
| F3 rompimento de volatilidade | m 0,5 | −99,16% | −99,44% | 4775 | 34,0% | 0,79 | −0,89% | −99,80% |
| F4 momentum | L 168 | −97,87% | −99,33% | 924 | 29,3% | 0,73 | −3,39% | −98,38% |
| F5 regime | rompimento 0,5 + R 300 | −84,33% | −90,27% | 2911 | 34,4% | 0,85 | −0,54% | −93,46% |
| F6 adaptativa | sem parâmetro livre | −97,63% | −99,11% | (não contadas) | — | — | — | −98,19% |
| F7 combinação F1–F4 | sem parâmetro livre | −97,63% | −98,49% | 13655 | 43,4% | 0,76 | −1,02% | −99,15% |

Retorno por ano (%):

| Família | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| F1 | +3,2 | −61,6 | −88,6 | −82,8 |
| F2 | −18,1 | −43,2 | −75,3 | −43,6 |
| F3 | −52,5 | −66,1 | −84,9 | −65,7 |
| F4 | +88,9 | −60,6 | −86,9 | −78,1 |
| F5 | −34,0 | −45,6 | −49,6 | −13,5 |
| F6 | +43,9 | −48,8 | −88,7 | −71,6 |
| F7 | +0,3 | −55,0 | −83,3 | −68,6 |

## 4. Resultados estatísticos

| Família | Sharpe | Sharpe ref. | p (bootstrap) | p Holm | DSR (N=60) | Sharpe dos vizinhos |
|---|---|---|---|---|---|---|
| F1 | −1,21 | 0,23 | 0,9998 | 1,0 | 0,0 | −1,72 |
| F2 | −1,10 | 0,23 | 1,0 | 1,0 | 0,0 | −0,94 |
| F3 | −1,50 | 0,23 | 1,0 | 1,0 | 0,0 | −1,88 |
| F4 | −0,69 | 0,23 | 0,992 | 1,0 | 0,0 | −0,74 |
| F5 | −0,72 | 0,23 | 0,968 | 1,0 | 0,0 | −0,99 |
| F6 | −0,68 | 0,23 | 0,992 | 1,0 | 0,0 | — |
| F7 | −1,30 | 0,23 | 1,0 | 1,0 | 0,0 | — |

Todas as famílias falham nos critérios 1, 2, 3, 4, 5, 6 e 9. Nenhuma chega perto da aprovação.

**Contraste com o desenvolvimento:** em 2019–2022, F5 (rompimento + regime R300) teve +3167% e Sharpe 1,69, e F4 momentum teve +119%. Na confirmação, todas perderam de 84% a 99%. É o padrão de sobreajuste ou de mudança de regime que o pré-registro existe para detectar. Os números do desenvolvimento não servem como evidência.

## 5. Custos
- O custo de 0,30% ida e volta pesa muito nas famílias de alto giro (F2 com 7131 e F7 com 13655 operações). Mas nenhuma família é positiva nem antes de dobrar o custo: o problema é o sinal, não só o custo.
- Execução do laboratório: CPU da VPS já contratada, sem chamada de API paga e sem rede no contêiner. Custo adicional: zero.

## 6. Riscos e limitações (declarados)
- O universo inclui altcoins pequenas e pares descontinuados. A referência pesos iguais caiu 89% no pico, porque 2023–2026 foi muito ruim para esse universo. Isso não muda a conclusão: as famílias foram piores que a referência.
- Ativos descontinuados: quando falta preço, o retorno conta como 0 (saída no último preço). Isso **favorece** as estratégias; as perdas reais seriam iguais ou maiores.
- Pesos de 1/10 reequilibrados a cada barra (aproximação). Não há modelo de liquidez nem de impacto de mercado além do custo fixo.
- **Defeitos de relatório encontrados (não mudam a decisão), corrigidos depois do resultado:**
  - o critério 7 da F6 e o critério 8 de F6 e F7 apareciam como "true", mas eram "não se aplica", conforme a Emenda 1 (itens 4 e 6);
  - um critério era gravado como texto "False" em vez de booleano.

  A lógica de decisão já seguia a Emenda 1; só a apresentação estava errada. Correção: a função `criterios()` agora devolve `"não se aplica"` explicitamente e tipos booleanos, com 5 testes novos em `test_criterios.py`. O `CONFIRMACAO.json` original fica preservado sem edição. A confirmação **não** foi reexecutada, porque ela é de uso único.

## 7. Estratégias rejeitadas
F1, F2, F3, F4, F5, F6 e F7: **todas rejeitadas**, nas configurações congeladas acima. Nenhum resultado foi omitido.

## 8. Pendências
- 24-D (Quant Arena): **não há família aprovada para entrar**. O protocolo permanece documentado, com só as referências caixa e comprar e manter. Construir a Arena agora não tem objeto, e fica suspensa até existir uma candidata aprovada por um novo pré-registro com dados inéditos.
- Os dados de 2019–2026 agora estão **examinados**. Não podem ser reutilizados como teste inédito: um novo laboratório exige dados posteriores a 2026-12-16, ou outro mercado.
- ~~Corrigir os defeitos de relatório da seção 6~~ (corrigido; ver seção 6).

## 9. Commits
5f3e8a2 (pré-registro), f38b906 (motor, testes, emenda 1), 68ffabd (escolhas congeladas e manifesto), e este commit (resultado).

## 10. Bloqueios
Nenhum bloqueio técnico. O bloqueio é de evidência: **não existe, até aqui, estratégia com vantagem comprovada após custos**. Nada aqui é promessa de rentabilidade. Dinheiro real continua desativado.
