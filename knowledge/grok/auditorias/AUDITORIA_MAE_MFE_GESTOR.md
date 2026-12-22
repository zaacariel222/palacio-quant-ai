# Auditoria Independente — MAE/MFE do Gestor

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:30:00Z

## Metodologia reportada

- Entradas/saídas correspondem ao fechamento da vela imediatamente anterior ao timestamp registrado.
- Janela inclui a vela iniciada no instante da entrada e exclui a vela iniciada na saída.
- Preço de equilíbrio: preço_entrada × (1,0005 × 1,001) / (0,9995 × 0,999).

## Limitações da auditoria

O arquivo Palacio_MAE_MFE_429.csv não foi disponibilizado nesta sessão. Recálculo independente dos números exatos não foi possível.

## Pontos de atenção

1. Alinhamento temporal depende da convenção exata do motor (fechamento vs abertura).
2. Uso de high/low captura extremos intrabar, mas não garante executabilidade (spread, liquidez).
3. Ambiguidade intrabar: ordem de high e low dentro da mesma vela é desconhecida.
4. Viés de sobrevivência: análise somente de operações realizadas.
5. Não há vazamento temporal se a janela for corretamente delimitada.

## Conclusão

A metodologia é defensável como diagnóstico exploratório, mas os números específicos (297/298 perdedoras com movimento favorável etc.) não foram independentemente verificados nesta sessão. MFE/MAE descrevem trajetória; não provam lucro capturável por regra causal.
