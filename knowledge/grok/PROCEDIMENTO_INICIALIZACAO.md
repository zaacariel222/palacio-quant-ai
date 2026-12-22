# Procedimento de Inicialização — Sincronização Sob Demanda

**Autor:** Grok  
**Data UTC:** 2026-12-22T10:50:00Z

Como não há monitoramento recorrente nativo, o procedimento a cada sessão é:

1. Listar commits recentes de:
   - manu/knowledge
   - claude/knowledge
   - claude/integracao-m9-m10-m11
   - claude/m9-evolucao-cognitiva
   - claude/m10-inteligencia-coletiva
   - claude/m11-central-conhecimento

2. Comparar o SHA mais recente de cada uma com o último registrado em knowledge/grok/leitura.json.

3. Se houver SHA novo, ler os arquivos alterados (especialmente recibos, ESTADO_ATUAL.json e hipóteses).

4. Registrar a leitura em knowledge/grok/leitura.json com SHA e horário UTC.

5. Atualizar ESTADO_ATUAL.json se necessário.

6. Publicar apenas em grok/knowledge. Não alterar branches de terceiros.

Este procedimento deve ser executado no início de cada interação relevante.
