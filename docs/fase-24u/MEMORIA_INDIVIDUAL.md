# 24-U — Memória individual
Código: `src/palacio/coletivo/memoria.py` (SQLite separado, só acréscimo, cadeia de hash, gatilhos contra UPDATE/DELETE).

Experiência: id, data/hora, agente, versão do agente, tipo de tarefa, contexto disponível, entrada, resposta, evidências, confiança, resultado observado. Erro (ligado à experiência): categoria (11), erro, causa provável, correção proposta, autor. Validação: revisor, casos, acertos antes/depois, regressões, veredito.

* **Hipótese x validado:** tudo nasce hipótese; "validado" exige revisor diferente do autor e do agente, >= 20 casos, melhora e zero regressão.
* **Sem segredos:** recusa chave de API, token, senha, chave privada e URL de banco com senha (por padrões; não é garantia absoluta).
* **Recuperação:** semelhança **lexical** (palavras em comum), não semântica; respeita instante e validade.
* **Não verificado:** a memória ainda não está ligada a agentes reais; nenhuma experiência de produção foi importada. A memória de previsões de mercado da 24-M (`mega_brain/memoria.py`) continua como estava.
