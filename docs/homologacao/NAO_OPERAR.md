# Inteligência para NÃO operar (experimental, inerte, somente simulação)

> `src/palacio/homologacao/nao_operar.py` está **DESLIGADO** (`LIGADO = False`) e **não é importado pelo pipeline** (teste de AST em `tests/test_nao_operar.py`). Funções puras: sem rede, IA, relógio, arquivo ou estado. Rótulo: **EXPLORATÓRIO**. **Nenhum critério foi aprovado como vantagem** (ver `INVESTIGACAO_PREJUIZOS.md` e `CAMPEONATO.md`).

## Critérios (limiares fixos, declarados antes dos testes)
Cada função devolve `(operar: bool, motivos: list[str])`; `avaliar(...)` agrega: basta um critério reprovar para ficar em caixa. Dados ausentes: falha fechada (não opera, motivo "dados insuficientes").
| Critério (função) | Pergunta | Regra |
|---|---|---|
| F1 `lateral` | Há tendência para seguir? | ADX(14) 1 h ≥ 20 |
| F2 `sem_vantagem` / `custo_maior_que_ganho` | O movimento esperado paga o custo? | ATR(14)% × √24 ≥ 3 × 0,30% (custo ida e volta de `palacio.custos`) |
| F3 `incerteza` | A volatilidade está excessiva? | ATR% abaixo do percentil 0,80 das 720 h anteriores |
| F4 `sem_confirmacao` | O movimento tem confirmação? | fechamento > SMA(50) |
| F5 `liquidez` | Há liquidez? | volume 24 h ≥ 0,8 × média 24 h das 720 h anteriores |
| F6 `horario` | Horário de baixa liquidez? | hora UTC fora de 0 a 5 |
| F7 `sequencia_improdutiva` | Sequência de perdas? | não operar após 3 perdas líquidas seguidas (no campeonato, só perdas das últimas 72 h) |
| F8 `exposicao` | Exposição desnecessária? | não abrir se o outro ativo já tem posição |
`features_pit(velas, ate=k)` calcula as características usando **apenas** `velas[:k]` (a última vela é a da hora anterior à entrada). Prova automatizada: `tests/test_nao_operar.py::test_sem_vazamento_do_futuro`.

## Comparação com a referência sem operação (caixa = 0%)
Sobre as mesmas 429 operações históricas, mesma divisão temporal (treino até 2025-12-31 / teste 2026), controle de bloqueio ao acaso. Tabela completa e números em `INVESTIGACAO_PREJUIZOS.md` §2 e `dados/investigacao_prejuizos.json`.
- Sem filtro: −US$ 743,51 (−7,44% de US$ 10.000). Caixa: 0.
- Todos os critérios juntos: 410 de 429 operações evitadas; perdas evitadas US$ 2.252,77; **ganhos perdidos US$ 1.571,42**; restam 19 operações com −US$ 62,16 (**ainda abaixo do caixa**); contra bloqueio ao acaso p = 0,86 (treino) e 0,37 (teste).
- Individualmente: nenhum aprovado; F5 (liquidez) e F6 (horário) pioram no teste.
- No campeonato (retornos reais de motor, teste de 2026): as variantes com `nao_operar` fazem 3 a 4 vezes menos operações e perdem menos que o conselho puro, mas ficam abaixo do caixa (−3,3% a −3,8% contra 0) e sem melhora demonstrável sobre a regra original.

## Conclusão
"Ficar em caixa" é a melhor referência desta janela: qualquer estratégia que opere perdeu, e os filtros testados só reduzem a exposição ao prejuízo na proporção do que deixam de operar. O módulo serve como instrumento de pesquisa e como critério objetivo para um futuro teste prospectivo (H-C de `HIPOTESES_PRE_REGISTRADAS.md` usa F1 e continua exigindo dados novos).
