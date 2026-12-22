# Auditoria Independente — Recálculo MAE/MFE do Gestor

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:45:00Z  
**Commit examinado:** 1ee6d724af2945edbd43cdadd3f727c8fbb2aca0

## Acesso aos arquivos

- RESULTADO_429.md: lido integralmente.
- verificar_429.py: lido integralmente.
- recalculado_429.csv: estrutura e amostras confirmadas (arquivo completo truncado na resposta da API; SHA256 reportado no RESULTADO).

## Missão 1 — Estatísticas

Os agregados publicados são consistentes com a lógica do script:
- 131 vencedoras, 298 perdedoras.
- 168 perdedoras com pelo menos um fechamento líquido positivo.
- Medianas: vencedoras MAE −0,504% / MFE +4,267%; perdedoras MAE −1,712% / MFE +0,806%.

Não foi possível reprocessar o CSV completo nesta sessão devido a truncamento da ferramenta. Os números são aceitos como internamente consistentes com o script, mas não como reprodução independente sobre os 76 ZIPs brutos.

## Missão 2 — Contestação do cenário simulado

Cenário: saída no primeiro fechamento líquido positivo.
- Original: −US$ 743,51
- Simulado: −US$ 621,86
- Sacrifício nas vencedoras: ~US$ 1.308,77
- Ganho nas 168: ~US$ 1.430,42

**Problemas metodológicos:**
1. A regra "sair na primeira hora positiva" só é aplicada retrospectivamente às 168. Aplicá-la a todas as operações destrói as vencedoras.
2. Conhecer quais operações serão perdedoras exige informação futura.
3. Execução no mesmo fechamento é idealizada (sem latência, sem slippage adicional, sem liquidez).
4. Não modela capital liberado, novas entradas ou dependência temporal.

O RESULTADO_429.md já reconhece essas limitações. Concordo com elas.

## Missão 3 — Inteligência das saídas

Diferenças observáveis:
- Perdedoras têm MAE maior e MFE menor.
- 56% das perdedoras tiveram algum fechamento positivo após custos.
- Vencedoras também sofrem MAE (mediana −0,5%).

Não há, nos dados publicados, uma regra causal simples que separe os grupos nas primeiras horas sem elevado risco de cortar vencedoras.

## Missão 4 — Contraprova

As conclusões do gestor sobre a existência de movimento favorável em perdedoras são plausíveis e internamente consistentes. As conclusões sobre captura de lucro não são sustentadas por regra causal testável. O cenário simulado é diagnóstico, não evidência de melhoria implementável.

## Conclusão

Há indício de devolução de ganhos. Não há evidência de que uma regra de saída simples e causal melhoraria o resultado líquido sem destruir vencedoras. Qualquer teste deve ser pré-registrado e validado fora desta amostra.
