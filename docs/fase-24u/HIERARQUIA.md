# 24-U — Hierarquia dos 24 agentes (experimental)
Gerado de `src/palacio/coletivo/hierarquia.py`. É um mapa de responsabilidades: **não concede permissão**, não altera `config/agents` e não roda em produção.

Regras: veto de mecanismo independente (CHALLENGER, AUDITOR, GUARDIAN, SENTINEL) não é revogável por nenhum nível; só 6 agentes usam IA (os demais são código, sem chamadas redundantes); EXECUTOR só tem o corretor simulado.

## Nível 1 — Diretoria executiva

### MAGNUS (IA)
- Responsabilidade: síntese e postura final simulada
- Autoridade: decide a postura SIMULADA; não libera risco, gasto nem ordem real
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; chamada de IA só com orçamento reservado
- Dependências: parecer_supervisor, parecer_strategist, objecoes, veto_risco
- Superior: PROPRIETARIO
- Comunicação: entrega evidência com fonte, instante e incerteza a PROPRIETARIO
- Aprovação: dependências presentes, contas conferidas, sem contradição aberta e sem veto
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: parecer_supervisor, parecer_strategist, objecoes, veto_risco; ou dado vencido


## Nível 2 — Conselho de supervisão

### SUPERVISOR (IA)
- Responsabilidade: qualidade e inconsistências dos relatórios
- Autoridade: aceita ou devolve análises
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; chamada de IA só com orçamento reservado
- Dependências: relatorios
- Superior: MAGNUS
- Comunicação: entrega evidência com fonte, instante e incerteza a MAGNUS
- Aprovação: dependências presentes, contas conferidas, sem contradição aberta e sem veto
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: relatorios; ou dado vencido

### STRATEGIST (IA)
- Responsabilidade: hipótese de estratégia a partir das evidências
- Autoridade: aceita ou devolve análises
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; chamada de IA só com orçamento reservado
- Dependências: relatorios
- Superior: MAGNUS
- Comunicação: entrega evidência com fonte, instante e incerteza a MAGNUS
- Aprovação: dependências presentes, contas conferidas, sem contradição aberta e sem veto
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: relatorios; ou dado vencido


## Nível 3 — Inteligência e pesquisa

### ATLAS (código)
- Responsabilidade: monitoramento de mercado e frescor dos dados
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: market_data
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: market_data; ou dado vencido

### ORACLE (IA)
- Responsabilidade: notícias com fonte verificável
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; chamada de IA só com orçamento reservado
- Dependências: noticias
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: noticias; ou dado vencido

### PULSE (IA)
- Responsabilidade: sentimento social
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; chamada de IA só com orçamento reservado
- Dependências: dados_sociais
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: dados_sociais; ou dado vencido

### LEVIATHAN (código)
- Responsabilidade: grandes investidores
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: onchain
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: onchain; ou dado vencido

### MACRO (código)
- Responsabilidade: contexto macroeconômico
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: macro_data
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: macro_data; ou dado vencido


## Nível 4 — Análise especializada

### VISION (código)
- Responsabilidade: padrões gráficos
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: market_data
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: market_data; ou dado vencido

### TREND (código)
- Responsabilidade: tendência
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: market_data
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: market_data; ou dado vencido

### VOLUME (código)
- Responsabilidade: volume
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: market_data
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: market_data; ou dado vencido

### FLOW (código)
- Responsabilidade: fluxo de ordens
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: order_book
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: order_book; ou dado vencido

### LEVELS (código)
- Responsabilidade: suportes e resistências
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: market_data
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: market_data; ou dado vencido

### EINSTEIN (código)
- Responsabilidade: estatística
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: market_data
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: market_data; ou dado vencido

### CHRONOS (código)
- Responsabilidade: backtesting
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: historico
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: historico; ou dado vencido

### MULTIVERSE (código)
- Responsabilidade: cenários Monte Carlo
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: historico
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: historico; ou dado vencido

### NEURAL (código)
- Responsabilidade: aprendizado de máquina
- Autoridade: produz evidência; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: historico
- Superior: SUPERVISOR
- Comunicação: entrega evidência com fonte, instante e incerteza a SUPERVISOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: historico; ou dado vencido


## Nível 5 — Contestação independente

### CHALLENGER (IA)
- Responsabilidade: contestar conclusões
- Autoridade: objeta e exige resposta; não decide
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; chamada de IA só com orçamento reservado
- Dependências: relatorios, parecer_strategist
- Superior: PROPRIETARIO
- Comunicação: entrega evidência com fonte, instante e incerteza a PROPRIETARIO; objeção vai também ao AUDITOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: relatorios, parecer_strategist; ou dado vencido


## Nível 6 — Auditoria

### AUDITOR (código)
- Responsabilidade: fundamentação, rastreabilidade e aprendizado
- Autoridade: registra não conformidade e pode invalidar conhecimento
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: registros
- Superior: PROPRIETARIO
- Comunicação: entrega evidência com fonte, instante e incerteza a PROPRIETARIO
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: registros; ou dado vencido


## Nível 7 — Controle de riscos

### GUARDIAN (código)
- Responsabilidade: limites de risco
- Autoridade: VETA; o veto não é revogável por nenhum nível
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: carteira, limites
- Superior: PROPRIETARIO
- Comunicação: entrega evidência com fonte, instante e incerteza a PROPRIETARIO; objeção vai também ao AUDITOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: carteira, limites; ou dado vencido

### CAPITAL (código)
- Responsabilidade: tamanho de posição
- Autoridade: VETA; o veto não é revogável por nenhum nível
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: carteira
- Superior: GUARDIAN
- Comunicação: entrega evidência com fonte, instante e incerteza a GUARDIAN; objeção vai também ao AUDITOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: carteira; ou dado vencido

### SHIELD (código)
- Responsabilidade: proteção de posições
- Autoridade: VETA; o veto não é revogável por nenhum nível
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: carteira
- Superior: GUARDIAN
- Comunicação: entrega evidência com fonte, instante e incerteza a GUARDIAN; objeção vai também ao AUDITOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: carteira; ou dado vencido

### SENTINEL (código)
- Responsabilidade: saúde operacional e dados vencidos
- Autoridade: VETA; o veto não é revogável por nenhum nível
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: saude
- Superior: PROPRIETARIO
- Comunicação: entrega evidência com fonte, instante e incerteza a PROPRIETARIO; objeção vai também ao AUDITOR
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: saude; ou dado vencido


## Nível 8 — Execução exclusivamente simulada

### EXECUTOR (código)
- Responsabilidade: execução SIMULADA
- Autoridade: registra ordem simulada já aprovada pelo risco
- Limites: sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção; só código
- Dependências: ordem_aprovada
- Superior: GUARDIAN
- Comunicação: entrega evidência com fonte, instante e incerteza a GUARDIAN
- Aprovação: dependências presentes e saída no formato exigido
- Contestação: conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente
- Abstenção: falta alguma entrada de: ordem_aprovada; ou dado vencido
