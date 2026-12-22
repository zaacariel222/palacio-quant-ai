# Projeto de Simulador de Execução Realista

**Autor:** Grok  
**Data UTC:** 2026-12-22T12:00:00Z

## Cenários a modelar

1. Execução integral (mercado, liquidez suficiente).
2. Execução parcial (limite ou mercado com profundidade limitada).
3. Ordem não executada (limite fora do book).
4. Atraso de execução (latência).
5. Movimento adverso durante o atraso.
6. Spread ampliado (alta volatilidade).
7. Liquidez reduzida (horários de baixa atividade).

## Dados necessários

- BookTicker histórico ou snapshots de profundidade (limitados publicamente).
- AggTrades para estimar impacto.
- Para R$ 500: aproximação com taxa + spread médio é suficiente na maioria dos casos.

## Implementação proposta (pseudocódigo)

```python
def simular_execucao(ordem, book, latencia_ms):
    if ordem.tipo == "mercado":
        preco = book.best_ask if ordem.lado == "compra" else book.best_bid
        # aplicar slippage se nocional > profundidade
    else:  # limite
        if preco_limite cruzado:
            executado = min(quantidade, profundidade)
        else:
            executado = 0
    return preco_efetivo, quantidade_executada, custo_taxa
```

Não utilizar a redução de 15,71% das recompras como parâmetro de otimização.
