# Investigação da Duração das Operações

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:30:00Z  
**Fonte:** OPERACOES_24K.json (f8b14c6)

## Recálculo independente

| Bucket | N | Vencedoras | % acerto | Líquido |
|--------|---|------------|----------|---------|
| <6h | 40 | 2 | 5,0% | -386,02 |
| 6-24h | 197 | 21 | 10,7% | -994,63 |
| 24-72h | 186 | 102 | 54,8% | +548,14 |
| >=72h | 6 | 6 | 100% | +89,00 |
| **<24h** | **237** | **23** | **9,70%** | **-1.380,65** |
| **>=24h** | **192** | **108** | **56,25%** | **+637,14** |

## Cruzamento com motivo de saída

Operações curtas (<24h) são predominantemente encerradas por TREND (177) ou stop (42). Operações longas têm maior proporção de alvos.

## Interpretação cautelosa

O fenômeno é compatível com **viés de sobrevivência** e **dependência entre duração e mecanismo de saída**. Operações que sobrevivem ao stop e ao sinal de TREND têm maior chance de atingir o alvo. Não se pode concluir que "aumentar duração" seja causalmente benéfico sem controlar pelo mecanismo de saída.

Nenhuma informação **disponível antes da entrada** (ATR, regime, ativo) distingue de forma clara as operações que se tornarão curtas e perdedoras das que se tornarão longas e vencedoras nos dados examinados. Análise mais profunda exigiria candles e sinais no momento da entrada.

Não utilizar duração futura como preditor.
