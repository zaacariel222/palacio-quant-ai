# 24-U — Evolução e comparação de versões
## Demonstração (`research/fase24/evolucao_24u/demonstracao.py`) — agente SIMULADO com defeitos injetados
80 problemas inéditos, de enunciado diferente daquele onde o erro foi visto (20 por tipo):

| Versão | soma errada | transcrição | fórmula errada | sem defeito | total |
|---|---|---|---|---|---|
| atual (sem memória) | 0/20 | 0/20 | 0/20 | 20/20 | 20/80 |
| memória só como hipótese | 0/20 | 0/20 | 0/20 | 20/20 | 20/80 |
| memória validada + conferência | 20/20 | 20/20 | 0/20 | 20/20 | 60/80 |
| referência determinística | 20/20 | 20/20 | 20/20 | 20/20 | 80/80 |

**O que prova:** o caminho erro -> lição -> validação independente -> recuperação em problema diferente -> conferência funciona e não usa hipótese não validada. **O que NÃO prova:** que um agente de IA aprende; o defeito é artificial e a correção vem da ferramenta. Erro de fórmula não é pego.

## Melhoria de agentes reais: NÃO COMPROVADA
Desenho pré-registrado (precisa de autorização e orçamento): mesmos itens inéditos da partição `avaliacao`, pareado, braços sem memória x memória validada, 3 repetições, McNemar + Holm; aprova só se reduzir erros sem regressão. Custo por braço e repetição: estimativa na casa de centavos com Haiku (NÃO VERIFICADA).

Versões de instrução não se promovem sozinhas; rollback = não usar o pacote (nada o importa em produção).

## Conselho e painel
`conselho.py`: análises independentes, conferência de formato, cálculo, contradição e fundamentação, vetos, conclusão simulada; agentes do mesmo modelo contam como uma voz. `painel.py`: dados por agente sem nota inventada (sem amostra = "evidência insuficiente"; sem custo = nulo). Não há tela: só a estrutura de dados.

## Desempenho local (notebook, memória em RAM)
5.000 registros: escrita ~2,2 s, uma consulta ~0,14 s, ~1,4 MB. **Na VPS: NÃO VERIFICADO.**
