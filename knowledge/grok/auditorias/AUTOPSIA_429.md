# Autópsia das 429 Operações

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:15:00Z  
**Fonte:** research/fase24/auditoria_24k/OPERACOES_24K.json (commit f8b14c6ae5809836bef831b7a78bef635746f5de)

## Recálculo independente

- N = 429
- Vencedoras: 131 (30,5%)
- Perdedoras: 298 (69,5%)
- Resultado bruto: -US$ 135,58
- Resultado líquido: -US$ 743,51
- Média líquida: -US$ 1,73
- Mediana líquida: -US$ 4,19
- Desvio-padrão: US$ 12,38
- Mínimo: -US$ 30,35
- Máximo: +US$ 38,72

## Concentração

As 20 piores operações somam -US$ 408,50, ou 54,9% do prejuízo líquido total. Confirma a concentração reportada.

## Por ativo

- BTCUSDT: 211 ops, -US$ 332,39
- ETHUSDT: 218 ops, -US$ 411,12

## Por motivo de saída

- Alvo: 34 ops, +US$ 1.052,59
- Stop: 46 ops, -US$ 820,33
- TREND virou baixa: 349 ops, -US$ 975,76

## Por duração (média líquida)

- 0-6h: -US$ 9,65
- 6-24h: -US$ 5,05
- 1-3d: +US$ 2,95
- >3d: +US$ 14,83

Operações mais longas tiveram resultado médio positivo. Operações curtas concentraram perdas.

## Limitações

Campos de taxas e slippage individuais não estão populados separadamente nos registros (totais estão no documento agregado). Sinais completos dos 24 agentes por operação não estão presentes.
