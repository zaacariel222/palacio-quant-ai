# Campeonato de arquiteturas (laboratório corrigido)

Substitui o `ARCHITECTURE_CHAMPIONSHIP.md` do Grok (INCONCLUSIVO). Código: `src/palacio/mega_brain/laboratorio.py`; execução:
`research/fase24/mega_brain_24m/analisar_campeonato.py` → `RESULTADO_CAMPEONATO.json`. **Período exploratório** 01/03/2025–15/12/2026
(15.720 h, BTC e ETH, 1 h, US$ 10.000 simulados). Já examinado em fases anteriores: não vale como validação. O período
a partir de 16/12/2026 (teste oficial) **não foi tocado**.

## Correções do laboratório do Grok (todas com teste em `tests/test_fase24m_laboratorio.py`)
| Limitação apontada | Correção |
|---|---|
| truncamento automático de séries | alinhamento por (timestamp, ativo); descartes reportados; duplicados/ausentes/não finitos rejeitados |
| soma simples de retornos | curva de patrimônio composta |
| Sharpe com √365 fixo | anualização pela frequência observada (8.766 períodos/ano em 1 h) |
| equivalência só pelo retorno final | exige decisões iguais **e** curvas iguais |
| drawdown sobre retornos | drawdown sobre o patrimônio |
| custos ausentes | 0,15 % por lado (taxa 0,10 % + derrapagem 0,05 %) sobre Σ\|Δposição\| (entrada, saída, inversão) |
| sem causalidade | defasagem por timestamp + teste de truncamento (`verificar_causalidade`) |
| IC inadequado | bootstrap por blocos |

Obs.: os documentos do Grok usam 0,16 %/lado; o custo real do corretor simulado é 0,15 %.

## Resultado
| Arquitetura | Status | Retorno composto | Queda máx. | Sharpe (freq. obs.) | IC95 da média exclui 0? |
|---|---|---|---|---|---|
| A = B (TREND+VOLUME+SENTINEL = núcleo) | executada | −7,44 % | −8,09 % | −1,65 | sim (negativo) |
| C (24 agentes originais) | **NÃO REEXECUTADA** (≈ 2 h de CPU); evidência 24-J: 0 decisões diferentes do núcleo em 15.720 h × 2 ativos, modo regras | = B | = B | = B | — |
| D (Mega Brain experimental) | executada | −3,70 % | −4,35 % | −1,00 | não (inclui 0) |
| E (SMA100, mesmo tamanho do núcleo) | executada | −12,62 % | −12,94 % | −2,49 | sim (negativo) |
| E (SMA100, 50 % por ativo) | executada | −77,92 % | −78,76 % | −2,49 | sim (negativo) |
| Referência comprar e manter 50/50 | executada | −41,77 % | −69,74 % | −0,31 | não |
| Referência caixa | executada | 0 % | 0 % | — | — |

**Conclusão do laboratório: `TODAS REPROVADAS`. Vencedor: nenhum.** Nenhuma arquitetura superou o caixa. D perde menos que B
principalmente porque opera menos (261 × 429 operações → menos custos), não por prever melhor (p ajustado de Holm = 0,307).
Concordância de decisões B × D: 87,3 % (κ = 0,68): **não são equivalentes**. Testes de causalidade de E: passam (BTC, ETH).

## Classificação dos dados
- A, B, D, E: **reconstruídos** por replay histórico em modo regras, sem IA, custos do corretor simulado. Não são decisões históricas reais.
- B do ChatGPT (núcleo com IA): **NÃO VERIFICADO** no período longo (exigiria chamadas pagas). Evidência curta: 0 de 14 decisões do conselho alteradas pela IA.
- C: ver tabela (reconstruído em 24-J).
- Dados sintéticos aparecem apenas no centro de treinamento (cenários de falha), nunca como prova de rentabilidade.
