# Fase 24-G — Inteligência de mercado (EXPLORATÓRIO)

**Pergunta:** as estratégias do Lab V2 fracassaram por ficarem expostas em condições inadequadas?

**Resposta, com base em dados já examinados:**
- **Em parte.** Sair do mercado quando a maioria dos ativos está abaixo da própria média reduziu muito as perdas e as quedas em todas as famílias, nos dois períodos.
- **Mas nenhum filtro tornou alguma família positiva em 2023–2026.** Em 2023–2026, as entradas da F1 feitas em mercado de **alta** também perderam (−10,3% por operação). O sinal em si falhou, e não só o momento de exposição.
- **As quedas máximas continuaram entre −54% e −95%**, muito acima do limite pré-registrado de −35%.

> ⚠️ **Natureza:** EXPLORATÓRIO.
> - 2019–2022 e 2023–2026 já foram examinados no Lab V2.
> - Os limites dos filtros (50% de amplitude, 1 milhão de USDT, 3× de volume) foram fixados antes desta rodada, mas sem pré-registro formal.
> - Os resultados abaixo **geram hipóteses para o Lab V3**; não confirmam nada.
> - Configurações das famílias: as congeladas (68ffabd). Motor: `motor_ref` (unidades, 0,15% por lado).

## 1. O que foi implementado
- `condicoes.py`: módulo experimental com as condições alta, baixa, lateral, volatilidade extrema, liquidez insuficiente, correlação excessiva, mudança de regime e risco sistêmico (nível do mercado), além de liquidez baixa e pico de volume (por ativo). **Tudo causal.**
- `test_condicoes.py`: 6 testes. Cobrem índice e amplitude com valor conhecido, correlação de séries idênticas igual a 1, pico de volume, liquidez, risco sistêmico numa queda correlacionada simulada e **perturbação do futuro**: nenhuma condição muda no passado quando o futuro é trocado.
- `estudo_24g.py`: perdas por condição na entrada e 7 variantes de exposição e filtros, nos dois períodos.
- `ESTUDO_24G.json`: saída completa, gerada na VPS sem rede e separada da operação oficial.
- `motor_ref.py`: ganhou o parâmetro `fracao_vaga`, para exposição máxima reduzida.

## 2. Ambiente de mercado (fração do tempo em cada condição)
| | Alta | Baixa | Lateral | Vol. extrema | Liquidez insuf. | Correl. excessiva | Mudança de regime | Risco sistêmico | Índice de pesos iguais |
|---|---|---|---|---|---|---|---|---|---|
| 2019–2022 | 38,0% | 44,4% | 16,3% | 10,6% | 36,3% | 7,1% | 26,4% | 17,2% | +295,7% |
| 2023–2026 | 31,0% | **53,6%** | 15,4% | 8,9% | 37,3% | 6,6% | 30,6% | 13,6% | **−56,2%** |

## 3. Retorno líquido por variante
Legenda das variantes:
- **G1:** só fica exposto quando ≥ 50% dos ativos estão acima da própria média de 120 barras.
- **G2:** fora em mercado de baixa ou em risco sistêmico.
- **G3:** sem ativos com volume médio abaixo de 1 milhão de USDT por 4 h.
- **G4:** não entra em pico de volume (> 3× a mediana).
- **G5:** exposição máxima de 50%.
- **G6:** fora em volatilidade extrema.
- **G7:** G2, G3 e G4 juntos.

**2019–2022**
| Família | Base | G1 | G2 | G3 | G4 | G5 | G6 | G7 |
|---|---|---|---|---|---|---|---|---|
| F1 Donchian 120 | −65,2% | **+827,9%** | +349,2% | −89,6% | +9,5% | −7,2% | −47,4% | +57,2% |
| F2 reversão | −70,8% | −28,2% | −54,5% | −75,6% | −69,7% | −36,7% | −79,6% | −55,7% |
| F3 rompimento | −67,7% | **+966,0%** | +824,6% | −72,7% | −60,4% | −13,6% | −75,3% | +359,8% |
| F4 momentum | +5,9% | **+538,5%** | +300,1% | −73,4% | +31,5% | +80,3% | −1,8% | +6,1% |
| F5 regime | +2487,8% | +2902,1% | +1804,3% | +548,0% | +2630,8% | +611,5% | +2281,3% | +757,5% |

**2023–2026**
| Família | Base | G1 | G2 | G3 | G4 | G5 | G6 | G7 |
|---|---|---|---|---|---|---|---|---|
| F1 Donchian 120 | −99,1% | −78,0% | −80,8% | −99,5% | −92,1% | −92,1% | −99,6% | **−59,0%** |
| F2 reversão | −93,6% | **−63,6%** | −77,9% | −79,4% | −93,9% | −71,3% | −97,7% | −74,4% |
| F3 rompimento | −99,4% | **−73,1%** | −86,1% | −98,7% | −98,8% | −90,8% | −99,4% | −77,7% |
| F4 momentum | −99,0% | −88,1% | −93,0% | −98,3% | −89,2% | −86,6% | −99,9% | **−82,6%** |
| F5 regime | −87,4% | −60,3% | −85,9% | −92,4% | −77,6% | **−60,2%** | −86,3% | −76,6% |

Queda máxima em 2023–2026 com G1: F1 −91,7%, F2 −71,0%, F3 −83,5%, F4 −94,6%, F5 −80,0%. A exposição média caiu de 38–97% (base) para 22–36% (G1).

## 4. Operações por condição na entrada (variante base, média por operação)
| Família | Período | Alta | Baixa | Lateral | Risco sistêmico | Liquidez insuf. |
|---|---|---|---|---|---|---|
| F1 | 2019–2022 | **+9,0%** (113) | +4,2% (423) | +0,8% (93) | +3,3% (99) | −4,7% (252) |
| F1 | 2023–2026 | **−10,3%** (84) | −3,9% (623) | −9,6% (114) | −7,1% (129) | −0,2% (321) |
| F4 | 2019–2022 | **+12,1%** (323) | −4,8% (293) | −0,4% (154) | +6,8% (115) | −3,7% (286) |
| F4 | 2023–2026 | +0,5% (299) | −2,7% (442) | −13,0% (162) | −6,5% (109) | −2,4% (361) |
| F3 | 2023–2026 | −0,5% | −1,0% | −1,7% | −1,0% | −0,5% |

Entre parênteses, o número de operações. Detalhes completos no JSON.

## 5. Conclusões (hipóteses, não resultados)
1. **Exposição em mercado ruim amplificou as perdas.** A amplitude (G1) foi o filtro mais consistente: melhorou todas as famílias nos dois períodos. É a hipótese mais forte para o Lab V3.
2. **Reduzir a exposição pela metade (G5) só divide o prejuízo**; não cria vantagem.
3. **O filtro de liquidez (G3) não ajudou e quase sempre piorou.** Isso contraria a intuição: nesta amostra, os ativos mais líquidos tiveram as piores perdas (coerente com a 24-F: comprar picos de volume foi ruim).
4. **Volatilidade extrema (G6) não protege**: sair nesses momentos piorou ou não mudou o resultado.
5. **Em 2023–2026, mesmo os filtros não salvam as famílias.** O sinal de tendência de curto e médio prazo em altcoins perdeu eficácia. Um filtro de mercado sozinho não basta.
6. **Nenhuma variante atenderia ao critério de queda máxima (−35%).**

## 6. Riscos e limitações
- Dados já examinados: os números de 2019–2022 com G1 (+828%, +966%) são **otimistas por construção**, porque o filtro foi escolhido sabendo que 2022 e 2024–2026 foram quedas.
- Os filtros foram aplicados às configurações congeladas do V2; não houve otimização dos limites. Mesmo assim, há 7 variantes × 5 famílias × 2 períodos = 70 comparações.
- O universo herda o viés de sobrevivência documentado na 24-F.

## 7. Estratégias rejeitadas
Nenhuma família e nenhuma variante foi aprovada; nada foi promovido. Nada vai para a Arena.

## 8. Pendências
O Lab V3 (24-H) deve pré-registrar, antes de qualquer dado inédito, o filtro de amplitude e a rotação para caixa. A confirmação precisa de dados **genuinamente inéditos**.

## 9. Commits
Ver o histórico do branch `claude/fase-21-auditoria`.

## 10. Bloqueios
Nenhum. A operação oficial não foi tocada. Dinheiro real continua desativado. Nada aqui é promessa de rentabilidade.
