# 24-U — Relatório final (19/12/2026)
**Entregue (experimental, testado):** hierarquia de 24 agentes em 8 níveis; memória individual e institucional; ciclo de aprendizado; metacognição por regras; academia de exercícios; conselho; dados de painel; verificadores independentes e protocolo; academia histórica com replay sem vazamento.

**Resultados honestos**
* Memória + conferência evita repetir erro de conta/transcrição em problema diferente **num agente simulado**; não pega erro de fórmula. **Melhoria em agente real: não comprovada.**
* Verificadores (exploratório): pegam metade das respostas erradas e acusam muitas certas.
* 6 agentes de IA valem ~2,8 opiniões independentes.
* Histórico: nenhuma regra com vantagem; memória não melhorou o resultado.

**Não feito:** tela do painel; ligação a agentes reais; intradiário; MACD/candlesticks no replay; medição na VPS; verificação das fontes originais das metodologias e de históricos de traders.

**Intocado:** produção, avaliação 24-T, holdout, período >= 16/12/2026, `config/agents`, limites. Zero chamadas pagas, zero agendamentos, zero deploy.

Reproduzir: `pytest tests/test_fase24u_*.py`; `python research/fase24/evolucao_24u/demonstracao.py`; `python research/fase24/evolucao_24u/academia_historica.py baixar <pasta>` e `rodar <pasta>`.

Documentos: HIERARQUIA, MEMORIA_INDIVIDUAL, MEMORIA_COLETIVA, APRENDIZADO, CENTRO_TREINAMENTO, EVOLUCAO_AGENTES, VERIFICACAO, ACADEMIA_HISTORICA, CONCLUSAO.
