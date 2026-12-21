# Inteligência individual dos 24 agentes — avaliação por eixo (homologação, missões 3)

Branch `claude/hml-inteligencia-agentes`. Sem chamada paga, sem rede, sem dinheiro real, sem produção, sem merge. Nada foi medido de novo com IA: esta avaliação **reaproveita a evidência já existente** (24-T, 24-U, 24-V, 24-X) e aplica uma regra única de classificação, sem inventar nota.

## 1. Conclusão primeiro

* **Inteligência individual comprovada: nenhuma, em nenhum agente de IA.** Os seis agentes de IA só foram medidos em **problemas gerais** (24-T: 12 dimensões × 15 itens, um modelo, uma repetição), nunca na própria especialidade. Por isso nenhum eixo de IA passa de "Parcial".
* **Os eixos "reconhecer situação desconhecida" e "especialização financeira" estão NÃO VERIFICADOS para os 24 agentes.** Nunca foram medidos.
* **Apenas 3 combinações agente×eixo chegam a "Comprovado"** (CAPITAL e SHIELD em interpretar a própria conta; GUARDIAN em objetar a partir do limite de drawdown). São aritmética determinística com verdade analítica, em 60 casos sintéticos, e **dois deles são redundantes ou não exercitados** no fluxo real (24-X). Não indicam inteligência.
* **Falhas medidas** (marcadas `*` na tabela): TREND (0% de abstenção em lateralização), VOLUME (0/128 manipulações simuladas), NEURAL (alega vantagem em 40% de passeios aleatórios; limite 10%), MAGNUS (matemática 2/15), CHALLENGER (matemática 7/15), STRATEGIST (calibração 8/15), contestação de ORACLE, PULSE, CHALLENGER e MAGNUS.
* Não há nota numérica de inteligência em lugar nenhum, e não deve haver: a evidência não sustenta comparar agentes numa escala única.

## 2. Regra de classificação (aplicada igualmente aos 24)

| Classe | Significado |
|---|---|
| **Comprovado** | Há item que o agente **poderia errar**, nas duas classes (acertar o caso positivo e o negativo), com verdade independente do autor, ≥ 50 casos (código). Para IA exige medição na **própria especialidade**, que não existe. |
| **Parcial** | Atende ao critério, mas com ressalva explícita: critério de uma classe só, verdade fixada pelo próprio autor, poucos casos, ou itens gerais. |
| **Não comprovado** | (a) **sem item discriminante** (todos acertam tudo, ou 1 a 4 casos, ou nenhum item errável), **ou** (b) **falha medida** (marcada `*`). Ausência de erro **não** é prova de excelência. |
| **NÃO VERIFICADO** | Nunca medido para aquele agente e eixo. |

**Teto não prova competência.** Nas 12 dimensões da 24-T, `coerencia`, `fato_vs_especulacao`, `evidencia_insuficiente`, `contradicao` e `memoria` tiveram 15/15 em **todos** os agentes. Um item que ninguém erra não separa bom de ruim; ele foi **tirado da conta** (o JSON lista, por eixo, quais dimensões foram excluídas por serem teto). Por exemplo, o ORACLE "acertou tudo" em `fato_vs_especulacao` (sua especialidade declarada) e isso **não conta** a favor dele: nenhum agente errou ali, então a bateria não distingue quem sabe de quem apenas não falhou.

**Mapeamento dimensão→eixo (IA, 24-T):** interpretar = contexto, fato_vs_especulacao, instrucoes, matematica, coerencia; detectar erro anterior = contradicao, premissa_falsa, memoria; contestar = contestacao; incerteza = incerteza, calibracao, evidencia_insuficiente. Decisão coletiva vem da ablação da 24-X; situação desconhecida, especialização financeira e evitar dano **não têm medidor para IA**.

## 3. Resumo por eixo (24 agentes)

`C` Comprovado · `P` Parcial · `NC` Não comprovado · `NV` NÃO VERIFICADO · `*` falha medida

| # | Agente | Tipo | Interpretar | Situação desconhecida | Erro anterior | Contestar | Incerteza | Decisão coletiva | Financeira | Evitar dano |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ATLAS | código | NV | NV | P | NV | NC | NC | NV | NV |
| 2 | ORACLE | IA | P | NV | P | NC* | P | NV | NV | NV |
| 3 | PULSE | IA | P | NV | P | NC* | P | NV | NV | NV |
| 4 | LEVIATHAN | código | NV | NV | NV | NV | NC | NC | NV | NV |
| 5 | MACRO | código | NV | NV | NV | NV | NC | NC | NV | NV |
| 6 | VISION | código | P | NV | NV | NV | NC | NC | NV | NV |
| 7 | TREND | código | P | NV | NV | NV | NC* | NC | NV | NV |
| 8 | VOLUME | código | NV | NV | NV | P | NV | NC | NV | NC* |
| 9 | FLOW | código | NV | NV | NV | NV | NC | NC | NV | NV |
| 10 | LEVELS | código | P | NV | NV | NV | NV | NC | NV | NV |
| 11 | EINSTEIN | código | NV | NV | NV | NV | NV | NC | NV | P |
| 12 | CHRONOS | código | NV | NV | NV | NV | P | NC | NV | NV |
| 13 | MULTIVERSE | código | P | NV | NV | NV | P | NC | NV | NV |
| 14 | NEURAL | código | NV | NV | NV | NV | NV | NC | NV | NC* |
| 15 | GUARDIAN | código | NV | NV | NV | NV | NV | NC | NV | C |
| 16 | CAPITAL | código | C | NV | NV | NV | NV | NC | NV | NV |
| 17 | SHIELD | código | C | NV | NV | NV | NV | NV | NV | NV |
| 18 | SENTINEL | código | NV | NV | P | NV | NV | P | NV | NV |
| 19 | SUPERVISOR | IA | P | NV | P | P | P | NV | NV | NV |
| 20 | CHALLENGER | IA | NC* | NV | P | NC* | P | NV | NV | NV |
| 21 | STRATEGIST | IA | P | NV | P | P | NC* | NV | NV | NV |
| 22 | MAGNUS | IA | NC* | NV | P | NC* | P | NV | NV | NV |
| 23 | EXECUTOR | código | NV | NV | NV | NV | NV | NC | NV | NV |
| 24 | AUDITOR | código | NV | NV | NV | NV | NV | NC | NV | NV |

### Contagem por eixo

| Eixo | Comprovado | Parcial | Não comprovado | NÃO VERIFICADO |
|---|---|---|---|---|
| Interpretar informações | 2 | 8 | 2 | 12 |
| Reconhecer situação desconhecida | 0 | 0 | 0 | 24 |
| Detectar erro anterior | 0 | 8 | 0 | 16 |
| Contestar outros agentes | 0 | 3 | 4 | 17 |
| Identificar incerteza | 0 | 7 | 7 | 10 |
| Contribuir para decisão coletiva | 0 | 1 | 16 | 7 |
| Especialização financeira | 0 | 0 | 0 | 24 |
| Evitar decisão prejudicial | 1 | 1 | 2 | 20 |

## 4. O que cada fonte sustenta (e não sustenta)

| Fonte | O que mede | Limite |
|---|---|---|
| 24-T (`docs/fase-24t/`, `MEDICOES.json`) | 6 agentes de IA, 180 itens cada, 12 dimensões, Haiku 5.5, 1 repetição | problemas gerais, não da função; instruções reais competem com o formato; IC95% ±5 a ±7 pp com n=180 |
| 24-V (`docs/fase-24v/`) | 18 agentes de código contra critérios fixados antes (commit `acc6eab`), cenários de 8 pares até 15/12/2026 | histórico já examinado; rótulos por regra (LEVELS quase circular); injeções do próprio autor; não mede previsão nem rentabilidade |
| 24-X (`research/fase24/conclusao_24x/`) | contribuição de cada agente por ablação (2.928 ciclos) | dados externos sintéticos; IA real não exercitada; **0 contribuição comprovada** |
| 24-U (`VALIDACAO_APRENDIZADO_REAL.md`) | memória e A/E | **aprendizado não demonstrado** (ver `APRENDIZADO_AE.md`) |

Reaproveitado sem duplicar: `coletivo/fichas.py` (critérios), `agents/registry.py`, `MEDICOES.json`, `CONTRIBUICAO_24_AGENTES.md`. O que é novo: `coletivo/avaliacao_agentes.py` (regra de classificação por eixo, melhorias), `research/homologacao/gerar_inteligencia.py` e `tests/test_avaliacao_agentes.py`.

Não executei medidor novo: os medidores da 24-V precisam dos candles e do livro da 24-T, que ficam fora do repositório. Os números usados são os gravados em `MEDICOES.json` (conferidos pela suíte, que recarrega e reclassifica).

## 5. Achados que importam

1. **A bateria da 24-T quase não discrimina em 5 de 12 dimensões** (teto). Só matemática, contestação, calibração, incerteza, instruções, premissa falsa e contexto (este por um único erro do CHALLENGER) separam agentes.
2. **A matemática é o ponto fraco comum** (MAGNUS 2/15, CHALLENGER 7/15, ORACLE e SUPERVISOR 8/15). A calculadora v2 existe; o efeito dela com IA real só será medido pelo A/E (braço C), **não executado**.
3. **Agentes de código com critério de uma classe só** (EINSTEIN: só falso positivo; CHRONOS e MULTIVERSE: frases fixas; LEVIATHAN, MACRO, FLOW: 1 a 4 casos) ficam em Parcial ou Não comprovado: passar nelas é compatível com um agente que nunca alerta.
4. **"Atende" na 24-V não é "Comprovado"** aqui: SENTINEL e ATLAS acertam em 396 a 480 casos, mas as falhas foram injetadas pelo próprio autor.
5. **Contribuição coletiva:** só o SENTINEL tem efeito medido (0/60 compras com ele, 60/60 sem). Para os 6 de IA o valor no conselho **nunca foi medido**.
6. **EXECUTOR e AUDITOR não têm medidor próprio** (cobertos por testes do motor e da trilha); permanecem NÃO VERIFICADOS nos eixos de competência.

## 6. Melhorias experimentais individualizadas (propostas, NÃO executadas)

As 24 fichas (`fichas_agentes/NN_agente.md`) trazem, para cada agente, hipótese, métrica pré-registrada, critério de sucesso fixado antes, número de itens novos, chamadas pagas e custo estimado (esperado e pior caso, a partir dos preços do protocolo A/E: US$ 0,000187 e US$ 0,00044 por chamada). Todas **dependem de autorização do fundador** com custo informado antes. Resumo:

* **Agentes de código (18):** 0 chamada paga; testes locais com itens novos e critério numérico fixado antes. As que mexem em produção (TREND, VOLUME, NEURAL) só depois do teste oficial e com autorização; a 24-X já registrou TREND V3 negativo, VOLUME V3 reprovado e NEURAL V3 sem atingir 80% de poder em 300 fechamentos.
* **Agentes de IA (6):** 1.490 chamadas pagas no total das propostas, aprox. US$ 0.28 esperado e US$ 0.66 no pior caso. O pior caso excede o limite diário de US$ 0,50, então a execução precisaria ser **dividida em dias** (limite mensal US$ 5), sempre depois do A/E.
* Em todas: itens com sementes novas, **nunca a semente do holdout**; lição/instrução entra como hipótese e só vale se passar no critério; sem busca ilimitada de parâmetros.

## 7. Lacunas e o que depende do fundador

| Lacuna | Dependência |
|---|---|
| Qualquer medição de IA na própria especialidade, em situação desconhecida, em mercado ou em decisão prejudicial | chamada paga e autorização com custo informado |
| Experimento A/E (efeito da memória e da calculadora) | autorização do fundador (o piloto de 3 agentes está registrado, teto US$ 0,50, mas **não foi executado**) |
| Especialização financeira | resultado simulado em dado futuro (sombra V3 só começa a contar em 04/01/2027, ≥ 180 dias) |
| Medidor próprio de EXECUTOR e AUDITOR; cenários de crise, volatilidade extrema e reversão para agentes de código | trabalho local, sem custo; não feito aqui |
| Medidores da 24-V reexecutados | exigem candles e livro fora do repositório |

## 8. Como reproduzir

```
python research/homologacao/gerar_inteligencia.py          # regenera docs/homologacao/dados/agentes_avaliacao.json e fichas_agentes/
python -m pytest tests/test_avaliacao_agentes.py -p no:cacheprovider -W ignore
```
O JSON `docs/homologacao/dados/agentes_avaliacao.json` é o contrato para o painel: indicadores sem dado suficiente vêm como `null` com o motivo ao lado, e há teste que falha se o JSON divergir do código.
