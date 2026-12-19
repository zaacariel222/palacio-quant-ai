# 24-U — Centro de treinamento
`coletivo/academia.py`: 8 categorias (conhecimento, matemática, interpretação, memória, contestação, informação falsa, excesso de confiança, recuperação operacional), três partições disjuntas e reprodutíveis (treino, validação, avaliação), gabarito por código. Testado que não repete itens da avaliação 24-T; o holdout não foi carregado por nenhum código desta fase.

Limites: exercícios simples, gerados por molde; medem formato e conta, não competência financeira. **Nenhum agente de IA foi treinado ou avaliado** (sem chamadas pagas). O treino de cenários adversos dos agentes de cálculo (24-M, `mega_brain/centro_treinamento.py`) continua valendo.
