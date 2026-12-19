# Relatório da missão noturna — 19/12/2026

**Resumo honesto:** o que melhorou foi o **sistema em volta dos agentes** (cálculo, revisão, conselho, memória, retomada). **Nenhum agente de IA demonstrou melhoria**, porque nenhum foi executado de novo. A 24-T segue com 780 de 1.170 chamadas: falta a sua chave.

## 1. O que foi implementado
| Missão | Entrega | Arquivos |
|---|---|---|
| 1 | Conciliação (abaixo) e executor pronto para retomar | — |
| 2 | Calculadora determinística (lista fechada de operações, unidades, Decimal + conferência em Fraction, dados ausentes, inconsistências, bloqueio por divergência, números inventados) e leitor dos moldes | `src/palacio/verificacao/{calculadora,leitor_t}.py` |
| 3 | Revisor v2 | `src/palacio/verificacao/revisor.py` |
| 4 | Conselho em 10 passos, com veto independente | `src/palacio/coletivo/conselho_t.py` |
| 5 | Memória persistente de erros por agente, com barreira contra contaminação | `src/palacio/coletivo/memoria_tarefas.py`, `research/fase24/memoria_24t/` |
| 6 | 6 hipóteses históricas fixadas antes de rodar | `research/fase24/evolucao_24u/hipoteses.py` |
| 7 | Espera crescente entre falhas, computador não suspende durante a execução, gravação pela metade isolada | branch 24-T, commit `6a1c66a` |

### Conciliação das contagens
* 180 itens × 6 agentes = **1.080 avaliações**; as 15 questões de coerência usam 2 chamadas ⇒ **1.170 chamadas**.
* **780 respostas reais = 724 avaliações + 56 segundas chamadas** de coerência. Os denominadores da tabela somam 724 (121+120+120+120+122+121) porque cada par de coerência vale 1 avaliação. Não há par pela metade.
* Faltam 390 chamadas = 356 avaliações + 34 segundas chamadas.
* Custo no livro **US$ 0,298086** = **US$ 0,137863** pelo uso devolvido pela API + **US$ 0,160224** de reserva lançada nas 390 falhas. A cobrança real no console da Anthropic está **NÃO VERIFICADA**.

## 2 e 3. Testes
* **Suíte completa local (Windows, PostgreSQL e Redis descartáveis): 941 passaram, 0 falharam** (598 s).
* CI Linux: ver a execução do commit desta missão na aba Actions da branch (conferida ao publicar).
* Falhas durante o desenvolvimento, já corrigidas: 1 teste da memória (filtro de datas).

## 4. Erros corrigidos
1. Falha de rede contava como chamada concluída (corrigido antes, `2e46938`).
2. A suspensão do computador podia derrubar a rede no meio da execução (causa provável do dia 19; o bloco de falhas foi instantâneo e contínuo).
3. Uma gravação pela metade travaria o assistente para sempre.
4. Revisor v1: contas intermediárias e negações geravam alarme falso.
5. Durante a sessão: filtro de datas da memória escondia lições; o primeiro revisor v2 lia conta intermediária como conclusão (99 alarmes falsos → 13).

## 5. Quantos agentes demonstraram melhorias?
**Zero.** Não houve chamada nova. Os números de conselho abaixo são do **sistema** aplicado às respostas antigas.

## 6. O verificador matemático funciona?
**A calculadora, sim; a interpretação pela IA, não foi testada.** Em itens novos dos mesmos moldes, leitor + calculadora reproduzem o gabarito (testes com 2 sementes); nos 56 erros do livro, a calculadora reproduz o gabarito em 43 e não há teste automático para os outros 13. Ela só lê os moldes da 24-T: para texto livre, a IA teria de montar a especificação, e a conferência "o número existe no enunciado" pega parte dos erros de leitura, não a escolha errada da operação.

| Revisor (detectar resposta errada) | Precisão | Revocação | Alarmes falsos |
|---|---|---|---|
| v1, respostas reais (724; 56 erradas) | 27% | 62% | 14% |
| v2 sem calculadora, respostas reais | 76% | 52% | 1,3% |
| v2 com calculadora, respostas reais | 81% | 96% | 1,9% |
| v1, cenários sintéticos inéditos (2 sementes) | 68–83% | 7% | — |
| v2 sem calculadora, inéditos | 100% | 51% | 0% |
| v2 com calculadora, inéditos | 100% | 87–89% | 0% |

* **Contaminação:** as regras foram ajustadas olhando as respostas reais; os cenários "inéditos" têm respostas sintéticas escritas por quem escreveu o revisor. **Nenhuma das duas medidas é independente.**
* Não pega: erro coerente em contestação e instruções (sem solucionador) e veredito contrário dito de forma sutil.

## 7. A memória evolutiva funciona?
**Funciona como registro e consulta; não há prova de que melhore um agente.** 56 erros registrados em `PalacioAvaliacao24T/memoria_agentes.sqlite` (fora do repositório), idempotente e encadeada por hash; 5 lições, **todas como hipótese** (não se promovem sozinhas). Antes de uma tarefa, o agente recebe só lições gerais sobre erros que ele mesmo cometeu; avaliação, holdout e enunciados já vistos não recebem nada. O "resultado posterior" só existirá quando houver teste novo. A semelhança é por tipo de operação, não por significado. Contagens por agente: `research/fase24/memoria_24t/RESUMO.json`.

## 8. O conselho hierárquico funciona?
**Nos dados de desenvolvimento, sim; não está validado.** 118 itens com os seis agentes:

| Estratégia | Acertos |
|---|---|
| Média individual | 108,7 |
| Voto majoritário | 113,0 |
| Referência Python | 114 |
| Conselho sem calculadora | 116 de 117 decididos (11 como "maioria fraca, revisar"; 1 escalado) |
| Conselho com calculadora | 118 de 118 (65 calculados, 53 por voto) |

O 118/118 **não é prova**: a parte calculada é a própria referência, e as regras de contestação foram escritas conhecendo os erros. **O teste limpo está preparado:** o código foi **congelado** (`research/fase24/conselho_24u/congelado.json`) antes de existirem as 390 respostas novas, e `avaliar.py <livro> --prospectivo` mede só elas, recusando se o código mudar.

## Academia histórica (missão 6)
Cesta de 8 pares, diário, 2019 a 15/12/2026. Exploratório: o período já foi examinado.

| Hipótese | Desenv. (p Holm) | Validação (p Holm) | Veredito |
|---|---|---|---|
| H1 volatilidade se agrupa | 0,219 (0,003) | 0,121 (0,024) | sustentada |
| H2 retorno tem memória | −0,111 (0,015) | −0,008 (1,0) | sumiu |
| H3 acima da média de 200 rende mais | +0,25%/dia (0,51) | +0,07% (1,0) | não demonstrada |
| H4 alvo de volatilidade melhora Sharpe | −0,20 (0,51) | −0,10 (1,0) | rejeitada |
| H5 repique após queda forte | +0,97% (0,50) | −0,02% (1,0) | não demonstrada |
| H6 fim de semana difere | +0,05% (0,73) | +0,15% (1,0) | não demonstrada |

Regimes: volatilidade anual da cesta entre 54% e 104%; retornos de +838% (2021) a −75% (2022). H1 serve para dimensionar risco, **não dá direção**. Todos os pares são sobreviventes (viés). Resultado completo: `RESULTADO_HIPOTESES.json`.

## Missão 7: autonomia e estabilidade
* Persistência, retomada, sem cobrança repetida de chamada concluída, teto diário/mensal/total, cadeia de hash: cobertos por testes. **Limite:** se a conexão cair depois de o servidor receber o pedido, pode haver cobrança de uma resposta perdida; a reserva de pior caso cobre o orçamento.
* Memória: o processamento offline inteiro usa ~17 MB de pico em Python e 5 s no notebook. Cabe com folga numa VPS de 8 GB; **não medido na VPS** e nada foi instalado.
* Dependências humanas: digitar chave e valores de consumo; rodar o assistente; renovar a VPS; autorizar publicação/merge; revogar a chave antiga; criar PRs.

## 9. A 24-T foi concluída?
**Não.** 780/1.170. Procedimento (PowerShell, um comando de cada vez):
```
cd "$env:TEMP\claude\s\429343612289\scratchpad\fase24j"
..\venv24q\Scripts\python.exe research/fase24/excelencia_24t/assistente_24t.py
```
Peça os valores atualizados da produção antes. No dia 19/12 UTC cabem ~175 chamadas (parcela restante de US$ 0,032); o resto a US$ 0,03 por dia. Ensaio com respostas falsas em cópia: 780 → 955 sem problema no livro.

## 10. Quanto foi gasto?
Nesta missão: **US$ 0** em IA. Avaliação: US$ 0,298086 no livro (0,137863 de uso). Produção no mês: US$ 0,6872 (consulta de 19/12 03:27 UTC).

## 11 e 12. O que depende de você e impedimentos reais
1. **Renovar a VPS antes de 14/01/2027** (vence antes do fim do teste oficial). O mais grave.
2. Rodar o assistente para as 390 chamadas.
3. Revogar a chave Anthropic antiga do histórico do servidor.
4. Autorizar a publicação após o teste (a produção roda código anterior).
5. Rentabilidade: sem estratégia aprovada; só dado futuro decide (não antes de ~julho/2027).

## 13. Há evidência de melhoria cognitiva?
**Não.** Há evidência exploratória de que **tirar a conta da IA** e **contestar contradições** reduz erros do sistema.

## 14. Há evidência de rentabilidade?
**Não.**

## 15. Próximas cinco prioridades
1. Renovar a VPS.
2. Completar as 390 chamadas e rodar a avaliação prospectiva do revisor e do conselho.
3. Com autorização e orçamento: teste pareado em itens inéditos (formato atual × justificativa antes × calculadora), ~US$ 0,05.
4. Conferir telas × backend (só leitura) e abrir os PRs.
5. Roteiro de publicação pós-teste com retorno.
