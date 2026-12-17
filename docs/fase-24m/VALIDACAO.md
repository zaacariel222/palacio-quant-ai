# Fase 24-M — Validação e pré-registro

## 1. Pré-registro (gravado ANTES de qualquer execução comparativa)
- Arquivo: `research/fase24/mega_brain_24m/preregistro.py` (`CRITERIOS`).
- sha256 dos critérios: `b9e72087193f95c1ea50c56c9f358d8c8eaccbe3fac32d90fd46bf462f6e5972`.
- Regra do conselho: `src/palacio/mega_brain/conselho.py` (`REGRA`), sha256 `d24efe73aca9f17a34935fdc34161bd0f4740b883c47b86cd314128674f9393e`.
- Registrado em 2026-12-17T21:55Z, no commit que antecede as execuções. Os scripts de comparação conferem os dois hashes e não rodam se algum tiver mudado.
- **Período:** 01/03/2025 a 15/12/2026. São dados **já examinados** (24-J e 24-K), por isso todo resultado aqui é **exploratório**, nunca confirmatório.
- **Holdout preservado:** nenhuma vela a partir de 16/12/2026 é lida.

## Resultados (executados depois do pré-registro; critérios NÃO alterados)
- **Critério "C supera A":** maior = sim; p Holm < 0,05 = **não** (0,307); queda máxima não pior = sim → **conclusão: NÃO provado**.
- A reproduz a 24-J (429 operações, −743,51; −7,44 %). C: 261 operações, −370,42 (−3,70 %), IC da expectativa [−3,01; +0,61].
- Ablação: sem VOLUME −8,70 %; sem objeção SMA100 −8,83 %; sem TREND 0 operações; sem SENTINEL idêntico a A (SENTINEL nunca bloqueou neste período).
- Referências: caixa 0 % vence todas; comprar e manter −42,42 %; entradas aleatórias −0,348 %/operação.
- Laboratório corrigido (campeonato): `CAMPEONATO_ARQUITETURAS.md` → TODAS REPROVADAS.
- **Por que as estratégias não mostram vantagem:** custos de 0,15 %/lado consomem a expectativa por operação (≈ −1,7 por operação); sinais descritivos de tendência sem poder preditivo mensurável (24 h: TREND −1,94 pp, VOLUME +1,88 pp, nenhum significativo); amostra em um regime de queda (BTC −47 %, ETH −38 %); observações autocorrelacionadas reduzem a amostra efetiva. Isto é diagnóstico, não busca de parâmetros: nenhum parâmetro foi otimizado.
