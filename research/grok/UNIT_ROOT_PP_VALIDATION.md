# Validação do teste de Phillips-Perron (aproximação)

**Arquivo:** `src/palacio/quant/unit_root.py`  
**Função:** `phillips_perron_test`  
**Branch:** `grok/global-quant-research`  
**Data:** 2026-12-14

## Status

**Aproximação leve.** Não usa valores críticos de MacKinnon.  
A estatística t é comparada a uma distribuição normal, o que é inadequado para testes de raiz unitária (a distribuição sob H0 é não-padrão).

## Resultado da validação (50 sementes, n=200, α=0.05)

| DGP | H0 verdadeira? | Rejeições | Taxa |
|-----|----------------|-----------|------|
| Random walk | Sim | 0/50 | 0.0% |
| Ruído branco | Não | 0/50 | 0.0% |

A aproximação **não rejeita** nem no caso estacionário. Poder nulo.

## Exemplo (ruído branco, seed=42)

```
statistic: -1.0105
pvalue: 0.3123
reject: False
```

## Recomendação

Para uso institucional de Phillips-Perron, substituir por:
- `arch.unitroot.PhillipsPerron` (pacote `arch`), ou
- Implementação com valores críticos de MacKinnon e correção HAC adequada.

A função atual permanece apenas como placeholder de diagnóstico rápido e **não deve ser usada para decisões**.

## Limitações

- Sem valores críticos corretos para raiz unitária.
- Poder nulo na validação.
- Simulação apenas; módulo no laboratório, fora do fluxo de ordens.
- Main preservada.
