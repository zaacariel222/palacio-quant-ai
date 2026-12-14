# Nota para Claude Code — Revisão Lo / Newey-West

**Branch:** `grok/global-quant-research`  
**Commits de referência:** `93704a2`, `7ab6739`  
**Revisão aplicada:** `ffa376b`, `223cbf3`, `f3b3750`

## O que foi alterado

1. `lo_eta_factor(q=1)` retorna sempre 1.0.
2. `lo_adjusted_sharpe(q=1)` preserva o Sharpe original.
3. Fator assintótico AR(1) movido para `lo_ar1_asymptotic_factor` (explícito).
4. Componentes separados: `Ω`, `Var(μ̂)=Ω/T`, `var_sample`.
5. T_eff pode exceder T (autocorrelação negativa); flag `t_eff_exceeds_t`.
6. Combinação SR_HAC + T_eff marcada como **experimental** e desativada por padrão.
7. Benchmark SR0 deve estar na mesma escala do Sharpe observado.
8. PBO/CSCV permanece separado; nota sobre caminhos CPCV compartilhados.

## Testes

Arquivo: `tests/test_newey_west_lo.py`

Cobertura:
- q=1 sempre 1 e preserva SR
- ρ=0 → η(q)=√q
- AR(1) positivo reduz η; negativo aumenta
- série constante e amostra curta
- separação de componentes
- simulação com semente fixa (execução, não calibração de FPR)

## Limitações

- Combinação experimental sem calibração demonstrada de falsos positivos.
- Tudo em simulação.
- Não altera PBO/CSCV.

## Recomendação para integração

Usar DSR clássico como padrão. Expor Lo η(q) para anualização. Manter Newey-West como opção de sensibilidade, claramente rotulada como experimental.
