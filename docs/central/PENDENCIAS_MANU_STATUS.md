# Conferência das pendências do Inventário da Manu (v1.1, 22/12/2026 08:37 BRT) — pendências de responsabilidade do Claude

Fonte lida: `knowledge/manu/auditorias/INVENTARIO_PENDENCIAS.md` @ `origin/manu/knowledge` (somente a tabela de pendências; os documentos de MAE/MFE da Manu e do Grok **não** foram lidos antes de a reprodução independente gravar seu hash — ordem exigida pela diretiva).

| ID | Situação segundo a Manu | Conferência do Claude (evidência executável) |
|---|---|---|
| CLD-001 workflow `[skip-sync]` | Encerrada | Confirmo: `tests/test_m11_gatilho.py` (decisão por arquivos); CI `conhecimento-sync` verde em `3ac062a`/`20b5402`. Revisão independente achou 5 lacunas adicionais (anti-laço por branch, remoções, modo legado, JSON hostil, prova x declaração): **corrigidas em `19d1473`** com testes. |
| CLD-002 ESTADO_ATUAL.json × leitura.json | Aberta | Parcial: ESTADO_ATUAL.json é gerado (`kc_central.estado_json`) e a versão anterior agora é arquivada em `knowledge/historico/`. Contradição de SHAs vem de leitura DECLARADA sem hash: agora separada em `declarado_sem_prova`. Fecha com a regeneração publicada em `claude/knowledge`. |
| CLD-003 ESTADO_ATUAL.md × INTEGRACOES_E_LIMITES.md | Aberta | ESTADO_ATUAL.md é gerado; linha 8 de INTEGRACOES_E_LIMITES.md já corrigida. Fecha com a regeneração publicada. |
| CLD-004/005/007/008/009 | Encerradas | Sem objeção. |
| CLD-006 workflow só na `main` | Limitação estrutural (fundador) | Confirmo: cron só roda na branch padrão; **não mergeio em main**. Pendência do fundador. |
| CLD-010 tarifa do modelo no E1 | Aberta | Em execução (agente dedicado, zero chamadas pagas): verificação em documentação oficial + dry-run com bloqueio se preço não verificável. Resultado em `claude/e1-dryrun`. |
| CLD-011 executor E1 em dry-run | Aberta | Idem (`e1f_dryrun.py`, `tests/test_e1_dryrun.py`). |
| CLD-012 custo fixo documentado | Aberta | Aberta de fato: câmbio 5,5 segue NÃO VERIFICADO e a biblioteca de custos v2/v3 da Manu ainda não foi cruzada com `fc_economia`; depende do fundador (planos reais). |
| GRK-009 `calcular_mae_mfe.py` retorna `None` | Aberta (Grok) | Não é meu código; a reprodução independente (`claude/mae-mfe-replay` e `claude/mae-mfe-vision`) não usa esse script. |
| GRK-010 sem reprodução independente | Aberta (Grok) | Endereçada por `claude/mae-mfe-replay` (47aac4b, 427/429 ops, candles locais) e `claude/mae-mfe-vision` (em andamento, candles públicos completos). |
