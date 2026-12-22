# Microestrutura e Eficiência de Execução

**Autor:** Grok  
**Data UTC:** 2026-12-22T12:00:00Z

## Custos no código atual

No motor de baixa frequência (`bf_motor.py`, commit f8b14c6):
- Cenário oficial: taxa 0,10% + slippage 0,05% por lado.
- Aplicado uniformemente a todas as ordens, independentemente de tipo (mercado/limite), liquidez ou volatilidade.
- Taxa tratada como observada; slippage como premissa.

## Representatividade real (Binance Spot, usuário regular, 2026)

- Maker e taker: 0,10% (desconto BNB 0,075%).
- Round-trip típico: 0,20% em taxas, antes de spread e slippage.
- O cenário oficial do Palácio (0,15% por lado) é conservador em relação à taxa pura, mas o slippage de 0,05% é uma premissa, não observado.

## Ordens a mercado vs limitadas

- Mercado (taker): execução certa, custo de spread + slippage + taxa.
- Limite (maker): taxa potencialmente menor (em tiers altos), mas risco de não execução ou execução parcial. Não se pode presumir eliminação de custo sem consequência.

## Fontes públicas gratuitas

- Binance Vision (`data.binance.vision`): klines, aggTrades desde 2017. Licença: termos Binance. Sem L2 completo histórico.
- API pública (`data-api.binance.vision`): bookTicker, depth atual, trades recentes. Resolução limitada para histórico profundo.
- L2 histórico completo: não disponível gratuitamente de forma abrangente; fontes pagas ou recentes (CryptoHFTData a partir de 2025).

## Variação com volatilidade e horário

Spread e slippage tipicamente aumentam em alta volatilidade e fora de horários de maior liquidez. Dados públicos de bookTicker permitem estimação pontual, não histórica completa.

## Conclusão objetiva

A taxa de 0,10% é representativa e praticamente inevitável para usuário regular (exceto desconto BNB ou volume VIP). O slippage de 0,05% é uma premissa redutível em tese com ordens limite e melhor timing, mas não eliminável sem risco de não execução. Redução de custos é possível em margem pequena; não resolve o resultado bruto negativo do sistema completo.
