# Auditoria de Privacidade — manu/knowledge (versão sanitizada)

- Branch auditada: `origin/manu/knowledge` @ `b6fb82c` — 34 arquivos em `knowledge/manu/`
- Autora: Manu — Missão 2 da Diretriz [t13u] — 22/12/2026 ~08:45 BRT
- Este documento **não reproduz nenhum dado sensível**. O detalhamento por linha foi entregue ao fundador em relatório privado.

## Taxonomia de risco

- **informacoes_comerciais_privadas**: Dados de negócio não públicos do projeto ou do fundador (contratos, planos, decisões comerciais).
- **dados_contratuais_individualizados**: Valores, datas de vencimento/renovação e condições de contratos específicos do fundador.
- **informacoes_de_clientes**: Dados de clientes do fundador ou do projeto.
- **enderecos_de_servidores**: IPs, hostnames privados, portas ou detalhes de acesso a servidores.
- **credenciais**: Senhas, chaves de API, tokens, chaves privadas.
- **identificadores_privados**: E-mails, IDs de conta/projeto/chat, documentos pessoais.
- **custos_pessoais_do_fundador**: Despesas pessoais ou de uso compartilhado do fundador.
- **informacoes_de_outros_projetos**: Nomes, domínios e custos de outros projetos do fundador.

## Classes

- **PÚBLICO**: Conteúdo de fontes públicas ou operacional sem dado privado.
- **INTERNO**: Metadados operacionais do projeto ou referências pontuais a custos documentados internamente; exposição baixa/moderada.
- **CONFIDENCIAL**: Dados contratuais individualizados, custos pessoais ou de outros projetos do fundador.
- **RESTRITO**: Credenciais, dados de clientes ou identificadores privados sensíveis.

## Contagem por classe

| Classe | Arquivos |
|---|---:|
| PÚBLICO | 24 |
| INTERNO | 8 |
| CONFIDENCIAL | 2 |
| RESTRITO | 0 |

## Classificação por arquivo

| Arquivo | Classe |
|---|---|
| knowledge/manu/ESTADO_ATUAL.json | PÚBLICO |
| knowledge/manu/auditorias/INVENTARIO_PENDENCIAS.json | INTERNO |
| knowledge/manu/auditorias/INVENTARIO_PENDENCIAS.md | INTERNO |
| knowledge/manu/auditorias/auditoria_e1_fatorial_2026-12-22.json | PÚBLICO |
| knowledge/manu/auditorias/auditoria_e1_fatorial_2026-12-22.md | PÚBLICO |
| knowledge/manu/auditorias/reauditoria_claude_grok_2026-12-22.json | PÚBLICO |
| knowledge/manu/hipoteses/hipoteses.json | PÚBLICO |
| knowledge/manu/hipoteses/hipoteses.md | PÚBLICO |
| knowledge/manu/leitura.json | PÚBLICO |
| knowledge/manu/pesquisas/INVENTARIO_PESQUISAS.json | INTERNO |
| knowledge/manu/pesquisas/custos/biblioteca_custos_2026-12-22.csv | PÚBLICO |
| knowledge/manu/pesquisas/custos/biblioteca_custos_2026-12-22.json | INTERNO |
| knowledge/manu/pesquisas/custos/biblioteca_custos_v2_2026-12-22.csv | PÚBLICO |
| knowledge/manu/pesquisas/custos/biblioteca_custos_v2_2026-12-22.json | CONFIDENCIAL |
| knowledge/manu/pesquisas/custos/controladoria_custos_v2_2026-12-22.md | CONFIDENCIAL |
| knowledge/manu/pesquisas/custos/investigacao_spread_real_2026-12-22.json | INTERNO |
| knowledge/manu/pesquisas/custos/investigacao_spread_real_2026-12-22.md | INTERNO |
| knowledge/manu/pesquisas/custos/relatorio_custos_2026-12-22.md | INTERNO |
| knowledge/manu/relatorios/2026-12-21.json | PÚBLICO |
| knowledge/manu/relatorios/2026-12-21.md | PÚBLICO |
| knowledge/manu/relatorios/2026-12-22.json | PÚBLICO |
| knowledge/manu/relatorios/2026-12-22.md | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-claude-5b85d4d.json | INTERNO |
| knowledge/manu/sincronizacao/2026-12-22-claude-62d2afa.json | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-claude-f7a06ba.json | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-claude-f8b14c6.json | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-grok-3645388.json | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-grok-3e2a571.json | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-grok-e9c22f6.json | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-grok-fa53ba0.json | PÚBLICO |
| knowledge/manu/sincronizacao/2026-12-22-monitor-1119z.json | PÚBLICO |
| knowledge/manu/sincronizacao/fiscalizacao_2026-12-22.json | PÚBLICO |
| knowledge/manu/sincronizacao/fiscalizacao_2026-12-22_6edf5a6.json | PÚBLICO |
| knowledge/manu/sincronizacao/telemetria_autonomia_24h.json | PÚBLICO |

## Achados (resumo sem dados sensíveis)

| Arquivo | Classe | Relevância | Tipos |
|---|---|---|---|
| knowledge/manu/pesquisas/custos/biblioteca_custos_v2_2026-12-22.json | CONFIDENCIAL | RELEVANTE | dados_contratuais_individualizados, informacoes_de_outros_projetos, custos_pessoais_do_fundador, informacoes_comerciais_privadas |
| knowledge/manu/pesquisas/custos/controladoria_custos_v2_2026-12-22.md | CONFIDENCIAL | RELEVANTE | dados_contratuais_individualizados, informacoes_de_outros_projetos, custos_pessoais_do_fundador |
| knowledge/manu/pesquisas/custos/biblioteca_custos_2026-12-22.json | INTERNO | MODERADA | informacoes_de_outros_projetos, dados_contratuais_individualizados |
| knowledge/manu/pesquisas/custos/relatorio_custos_2026-12-22.md | INTERNO | MODERADA | informacoes_de_outros_projetos |
| knowledge/manu/auditorias/INVENTARIO_PENDENCIAS.json | INTERNO | MODERADA | informacoes_de_outros_projetos |
| knowledge/manu/auditorias/INVENTARIO_PENDENCIAS.md | INTERNO | MODERADA | informacoes_de_outros_projetos |
| knowledge/manu/pesquisas/INVENTARIO_PESQUISAS.json | INTERNO | BAIXA | informacoes_de_outros_projetos |
| knowledge/manu/sincronizacao/2026-12-22-claude-5b85d4d.json | INTERNO | BAIXA | dados_contratuais_individualizados |
| knowledge/manu/pesquisas/custos/investigacao_spread_real_2026-12-22.json e .md | INTERNO | BAIXA | informacoes_comerciais_privadas |

Sem ocorrência: endereços de servidores, credenciais, identificadores privados e informações de clientes.

## Contexto
Os documentos-fonte do Claude (ex.: docs/fase-24m/CUSTOS.md em origin/claude/controladoria-financeira) já contêm parte desses dados no mesmo repositório público; a exposição não é exclusiva de manu/knowledge.

## Recomendações estruturais

- Publicar em repositório público apenas valores agregados/anonimizados de custos do fundador; detalhamento contratual fica no store privado.
- Adotar verificação de privacidade antes de cada publicação em manu/knowledge.
- Sanitização futura, se autorizada, deve ser feita por novo commit (append-only), sem reescrever histórico.
- Limpeza de histórico só com autorização explícita do fundador.
- Os novos arquivos v3 desta entrega já seguem a regra de sanitização.

Histórico do GitHub não foi reescrito.
