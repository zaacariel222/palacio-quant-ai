# Relatório executivo — evolução dos agentes (24-V, 19/12/2026)

Branch `claude/fase-24v-evolucao-agentes`. Sem chamada paga, sem deploy, sem merge. O experimento A–F não foi tocado. Tudo aqui é laboratório.

## Respostas curtas
### Quanto falta para concluir o produto?
Para a **plataforma de simulação**: quatro passos, nenhum deles é código novo de inteligência — renovar a VPS, encerrar o teste oficial (não antes de 15/01), publicar as correções já prontas com sua autorização, e conferir telas × API (ainda **não verificado**). Não dou percentual: não há base para um número.

Para **operar com confiança de rentabilidade**: não há prazo garantido e o resultado esperado pelo próprio pré-registro é que nenhuma estratégia passe.

### Quais são os verdadeiros impedimentos?
1. **A VPS vence em 14/01/2027 às 13:24 UTC e está sem renovação** (conferido hoje, só leitura). Vence antes do fim do teste oficial. Sem ela param o teste e as sombras.
2. Nenhuma estratégia aprovada; só dado futuro pode aprovar uma.
3. Aprendizado dos agentes não demonstrado (experimento A–F autorizado, ainda não rodado).
4. Chave antiga no histórico do servidor, por revogar (ação sua).
5. Escala econômica: R$ 109/mês de VPS sobre R$ 500 exigiria cerca de 22% brutos ao mês só para empatar.

*Aviso de cobrança:* na mesma conta há um "Ecommerce Growth" em teste grátis com **renovação automática em 14/01/2027 (R$ 24,99/mês)**. Se você não usa, cancele antes. Não mexi em nada.

### Quais agentes precisam de mais atenção?
| Agente | Medido | Problema |
|---|---|---|
| **NEURAL** | alega superar a referência em **40%** de passeios aleatórios (limite 10%) | promete vantagem onde não existe |
| **TREND** | acerta a direção em 93%, mas em lateralização **sempre** indica direção (0% de abstenção) | não sabe dizer "não sei" |
| **VOLUME** | não percebe pico artificial seguido de colapso (0 em 128) | manipulação passa |
| **MAGNUS** | matemática 2/15 | decide sobre contas que erra |
| CHALLENGER, ORACLE, SUPERVISOR | matemática 7–8/15; contestação fraca | usar a calculadora e medir a contestação |

Nenhum dos três agentes de código acima tem autoridade para operar sozinho: o motor de risco continua independente. Fichas dos 24: [FICHAS_AGENTES.md](FICHAS_AGENTES.md).

**"Atende" não quer dizer excelente.** Vários critérios são estreitos (LEVIATHAN e MACRO: só declarar fonte ausente, 1 caso) e o de LEVELS quase repete a regra do próprio agente. FLOW, EXECUTOR, AUDITOR e os seis de IA não têm prova suficiente.

### Como comprovar aprendizado real?
Erro registrado → lição como **hipótese** → teste em problemas inéditos (≥ 20 por agente e categoria na validação; mais acertos e nenhuma regressão) → só então ela chega à decisão → medir a reincidência depois. O experimento A–F faz exatamente isso. **Hoje: 0 lições validadas em qualquer agente.** Ler a resposta certa ou acertar item já visto não conta.

### O que pode ser automatizado com segurança?
| Pode | Não pode (continua humano) |
|---|---|
| testes e CI, backup e teste de restauração, alertas, integridade diária, sombras | promover lição ou estratégia |
| registrar erros no diário, gerar as fichas, rodar os medidores sem IA | publicar na produção, mudar risco ou orçamento |
| coletar dentro de teto já autorizado | digitar chave, aprovar gasto, qualquer dinheiro real |

### Caminho mais curto para testar rentabilidade líquida de forma confiável
**Não construir nada novo.** A sombra V3 já está instalada, com custos e critérios pré-registrados: começa a contar em **04/01/2027**; exige **≥ 180 dias e ≥ 30 operações** (não antes de ~03/07/2027) e, se aprovar, **mais 90 dias** em observação (~outubro/2027). O necessário é: renovar a VPS, não mexer nos parâmetros e conferir a integridade diária. A sombra B é só descritiva: ela já foi reprovada.

## 1. Memória evolutiva
`coletivo/diario.py`: uma visão por agente sobre a memória que já existia (só de acréscimo, encadeada) — decisões e justificativas, erros, causas (**hipóteses de causa**), correções, reincidências, lições, evidências de melhoria e lições invalidadas. Lição é do próprio agente, nasce hipótese, e só a validada e vigente chega à decisão; há teste de autoaprovação bloqueada.

Populado com os erros reais da 24-T: 98 erros; todos os seis agentes reincidem em **matemática** e **contradição**. Lições: 2 a 5 por agente, **todas em hipótese**. Ele não está ligado à produção.

## 2. Hierarquia: benefício de cada nível
180 itens da 24-T, média por agente inicial. **Exploratório: regras escolhidas depois de ver as respostas.**

| Nível | Acertos | Chamadas | Corrigidos | Estragados |
|---|---|---|---|---|
| 1 especialista | 163,7 | 195 | — | — |
| 2 + verificação matemática | 174,8 | 195 | 11,2 | 0 |
| 3 + contestação independente | 175,3 | 204 | 0,8 | 0,3 |
| 4 + conselho (só nos casos escalados) | 178,0 | 223 | 2,7 | 0 |
| 5 + veto de risco | 178,0 | 223 | 0 | 0 |
| 6 + auditoria e aprendizado | 178,0 | 223 | 0 | 0 |

* **Quase todo o ganho vem da verificação, que não custa chamada nenhuma.**
* Conselho em todo problema custaria 1.170 chamadas para os mesmos 178.
* Veto e auditoria mostram zero porque não podem aparecer aqui: os itens não têm operação proibida nem segunda rodada. Isso **não** os torna inúteis; torna o benefício **não medido** nesta base.

## 3. Os 24 agentes
6 usam IA e 18 são código. Critérios gravados antes das medições (commit `acc6eab`). Falham: TREND, VOLUME, NEURAL. Não corrigi nenhum: são código de produção e o teste oficial está em curso. Correções propostas (para depois dele): NEURAL só alegar vantagem com teste de significância; TREND responder WAIT quando a força da tendência for baixa; VOLUME objetar também volume anormalmente alto.

## 4. Inteligência de mercado
`coletivo/cenarios_mercado.py`: janelas de 120 dias de 8 pares (2019 a 15/12/2026), nove situações naturais rotuladas por regra fixa e três simuladas (manipulação, falta de liquidez, lacunas). Partição de desenvolvimento (até 2023) e de validação (2024 em diante). O leitor **recusa** dados a partir de 16/12/2026.

| Medida (validação) | Resultado |
|---|---|
| TREND: direção em tendência | 92,6% (68) |
| TREND: abstenção em lateralização | **0%** (60) |
| LEVELS: rompimento verdadeiro / falso | 100% / 100% (circular) |
| VOLUME: baixa liquidez | 99,4% (158) |
| VOLUME: manipulação simulada | **0%** (128) |
| ATLAS e SENTINEL: lacunas; alarme falso | 100%; 0% (396) |

Limites: histórico já examinado; 8 pares sobreviventes; crise, volatilidade extrema e reversão existem na biblioteca, mas **nenhum agente de código foi feito para reconhecê-las** — é uma lacuna, não um resultado. Os agentes de IA **não foram avaliados** em mercado (exige chamada paga); há a função que esconde datas e nome do ativo para quando forem.

## 5. O que falta, por categoria
| Categoria | Itens |
|---|---|
| **Essencial para funcionar** | renovar a VPS; terminar o teste oficial; publicar as correções 24-J (com autorização); conferir telas × API |
| **Essencial para segurança** | revogar a chave antiga; acompanhar o teste de restauração; cópia externa dos backups; manter risco independente |
| **Essencial para validar rentabilidade** | VPS ativa; sombra V3 sem mudanças por ≥ 180 dias; integridade diária; custos líquidos |
| **Opcional** | experimento A–F; correções de TREND, VOLUME e NEURAL; cenários com IA; segundo modelo |
| **Complexidade desnecessária** | 4 memórias (`mega_brain/memoria`, `coletivo/memoria`, `memoria_controlada`, `conhecimento`); 4 conselhos/fluxos; 2 versões de "instruções v2"; `mega_brain` com 2.108 linhas sem uso oficial |

**Recomendação sobre a complexidade:** não apagar agora (o experimento congelado depende de parte). Depois do resultado do A–F, ficar com **uma** memória (`coletivo/memoria` + `diario`) e **um** fluxo, e arquivar o resto. Não abrir nova fase para isso.

## Resultados negativos registrados
Aprendizado não demonstrado; TREND, VOLUME e NEURAL falham em critério; contestação sozinha quase não ajuda (+0,8 e −0,3); memória recupera mal em texto novo (24-U); nenhuma estratégia aprovada.

## Como reproduzir
```
python research/fase24/evolucao_24v/medir.py <pasta_candles> --livro <livro_24t> --saida research/fase24/evolucao_24v/MEDICOES.json
python research/fase24/evolucao_24v/diario_e_niveis.py <livro_24t> --saida research/fase24/evolucao_24v/DIARIO_E_NIVEIS.json
python research/fase24/evolucao_24v/gerar_fichas.py
python -m pytest tests/test_fase24v_evolucao.py
```
Os candles e o livro da 24-T ficam fora do repositório.
