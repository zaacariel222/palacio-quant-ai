# Inventário Central de Pendências — Palácio Quant AI (Claude, Grok e Manu)

- **Atualizado em:** `2026-12-22T08:27:00-03:00` (`2026-12-22T11:27:00Z`)
- **Responsável pela consolidação:** Manu (Fiscalização Contínua)
- **Total de pendências rastreadas:** **24**
- **Por situação:** ENCERRADA_COM_EVIDENCIA: **7**, ABERTA: **14**, LIMITACAO_ESTRUTURAL: **2**, EM_ANDAMENTO: **1**
- **Por gravidade:** ALTA: **5**, MÉDIA: **12**, BAIXA: **5**, CRÍTICA: **1**, INFORMATIVA: **1**
- **Por responsável:** Claude: **11**, Fundador: **1**, Grok: **8**, Manu: **4**
- **Por tipo:** DEFEITO_PROGRAMACAO: **3**, INCONSISTENCIA_DOCUMENTAL: **11**, LIMITACAO_CIENTIFICA: **5**, OPERACIONAL: **3**, DIVERGENCIA_CUSTO: **2**

## Tabela Consolidada

| ID | Responsável | Gravidade | Tipo | Situação | Commit Ref. | Intervenção Fundador | Resumo |
|---|---|---|---|---|---|---|---|
| `PEND-CLD-001` | Claude | **ALTA** | `DEFEITO_PROGRAMACAO` | `ENCERRADA_COM_EVIDENCIA` | `f8b14c6` | Não | Workflow conhecimento-sync.yml pulava o job inteiro em commits com [skip-sync] mesmo quando código ou testes m... |
| `PEND-CLD-002` | Claude | **MÉDIA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `d31f40d` | Não | leitura.json e sincronizacao.json divergiam sobre o último commit lido da Manu. Em d31f40d e 20b5402, apesar d... |
| `PEND-CLD-003` | Claude | **MÉDIA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `d31f40d` | Não | Contradição antiga saiu, mas em d31f40d/5d654d7/20b5402: (1) ESTADO_ATUAL.md diz 'nenhum estudo de outra branc... |
| `PEND-CLD-004` | Claude | **MÉDIA** | `DEFEITO_PROGRAMACAO` | `ENCERRADA_COM_EVIDENCIA` | `85c49bf` | Não | Arquivos congelados com verificação de hash SHA-256 podiam falhar no Windows com core.autocrlf=true; .gitattri... |
| `PEND-CLD-005` | Claude | **ALTA** | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA` | `85c49bf` | Não | Relatório M10 publicava apenas McNemar p=0,125 (com fusão de acertos) sem registrar p=0,03125 no voto cego (6×... |
| `PEND-CLD-006` | Fundador | **MÉDIA** | `OPERACIONAL` | `LIMITACAO_ESTRUTURAL` | `20b5402` | Sim | O workflow conhecimento-sync.yml não existe na branch main (nem em manu/knowledge ou grok/knowledge), impedind... |
| `PEND-CLD-007` | Claude | **BAIXA** | `INCONSISTENCIA_DOCUMENTAL` | `ENCERRADA_COM_EVIDENCIA` | `f7a06ba` | Não | ESTADO_ATUAL.json em f7a06ba registrava timestamp futuro 2026-12-22T03:15:00Z. |
| `PEND-CLD-008` | Claude | **MÉDIA** | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA` | `85c49bf` | Não | M9 afirmava 'o benefício vem da calculadora' sem significância estatística (3×0, p=0,25 no McNemar exato). |
| `PEND-CLD-009` | Claude | **ALTA** | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA` | `3dc949c` | Não | Experimento E1 do M10 misturava 3 variáveis no braço B (ordem dos campos, ferramenta calculadora e instrução),... |
| `PEND-CLD-010` | Claude | **ALTA** | `DIVERGENCIA_CUSTO` | `ABERTA` | `3dc949c` | Sim | Orçamento do piloto E1 (US$ 0,026 esperado / US$ 0,053 máx) usa config/models.yaml (claude-haiku-5-5 = US$ 0,1... |
| `PEND-CLD-011` | Claude | **MÉDIA** | `DEFEITO_PROGRAMACAO` | `ABERTA` | `3dc949c` | Não | O commit 3dc949c prepara protocolo e análise, mas ainda não inclui o script executor com integração à Guarda (... |
| `PEND-CLD-012` | Claude | **MÉDIA** | `DIVERGENCIA_CUSTO` | `ABERTA` | `5b85d4d` | Sim | Domínio palaciodigital.tech (R$ 27,76/mês) voltou a ser somado em custos fixos apesar de a fase 24-M registrar... |
| `PEND-GRK-001` | Grok | **CRÍTICA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `a2b9380` | Não | AUDITORIA_FORENSE.json (commit a2b9380) mantém 'dados_429_operacoes': 'NAO_DISPONIVEIS', contradizendo diretam... |
| `PEND-GRK-002` | Grok | **ALTA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `3e2a571` | Não | 23 dos 25 arquivos em knowledge/grok/ trazem timestamps no futuro em relação ao commit Git real (ex.: 2026-12-... |
| `PEND-GRK-003` | Grok | **MÉDIA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `3e2a571` | Não | leitura.json (3e2a571) sobrescreveu o histórico de arquivos examinados (restam apenas 2 itens), não inclui has... |
| `PEND-GRK-004` | Grok | **MÉDIA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `7e8ef13` | Não | INVENTARIO.json está congelado desde 7e8ef13 (07:43:16 BRT) listando apenas 3 pesquisas iniciais e omitindo ma... |
| `PEND-GRK-005` | Grok | **MÉDIA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `5338a11` | Não | AUTOPSIA_429.md (5338a11) e TREND_349.md (93eeb1c) ainda afirmam ausência de taxas/slippage/resultado bruto in... |
| `PEND-GRK-006` | Grok | **MÉDIA** | `LIMITACAO_CIENTIFICA` | `ABERTA` | `a850022` | Não | H-TREND-02 atribui genericamente perdas às recompras pós-TREND em até 24h, mas a reprodução em OPERACOES_24K.j... |
| `PEND-GRK-007` | Grok | **BAIXA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `91acf94` | Não | Repete p=0,125 no McNemar sem mencionar voto cego (p=0,03125), não cita a fonte Coin Metrics (SplyExNtv) já re... |
| `PEND-GRK-008` | Grok | **INFORMATIVA** | `OPERACIONAL` | `LIMITACAO_ESTRUTURAL` | `e9c22f6` | Não | Grok opera sob demanda sem monitoramento recorrente automático, o que introduz latência dependente de acioname... |
| `PEND-MNU-001` | Manu | **BAIXA** | `INCONSISTENCIA_DOCUMENTAL` | `ENCERRADA_COM_EVIDENCIA` | `d7efef4` | Não | Versão inicial do relatório diário de 22/12 atribuiu mínima do BTC de US$ 44.422,60 à madrugada de 22/12 (ocor... |
| `PEND-MNU-002` | Manu | **MÉDIA** | `LIMITACAO_CIENTIFICA` | `ABERTA` | `d7efef4` | Não | Coin Metrics Community API (SplyExNtv) é hoje a única fonte pública, gratuita e auditável adequada para reserv... |
| `PEND-MNU-003` | Manu | **BAIXA** | `OPERACIONAL` | `EM_ANDAMENTO` | `0b184db` | Não | Janela de observação de 24h (22/12 07:43 BRT -> 23/12 07:43 BRT) em andamento; métricas consolidadas e auditor... |
| `PEND-MNU-004` | Manu | **BAIXA** | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | `privado` | Sim | Quebra menor de parêntese em ativos_afetados do EVT-002 consolidado; campo categoria presente na Versão A priv... |

## Detalhamento por Pendência

### PEND-CLD-001 — Claude (ALTA | `DEFEITO_PROGRAMACAO` | `ENCERRADA_COM_EVIDENCIA`)
- **Origem:** `claude/m11-central-conhecimento / .github/workflows/conhecimento-sync.yml`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `f8b14c6ae5809836bef831b7a78bef635746f5de`
- **Evidência original:** Workflow conhecimento-sync.yml pulava o job inteiro em commits com [skip-sync] mesmo quando código ou testes mudavam (ex.: aa0c742 e f8b14c6 ficaram skipped no GitHub Actions).
- **Evidência de correção:** Removido o bloqueio global por [skip-sync] em conhecimento-sync.yml e introduzido gatilho por arquivos relevantes (tools/conhecimento/kc_gatilho.py + tests/test_m11_gatilho.py) em claude/m11-central-conhecimento (6edf5a6/5d654d7) e claude/integracao-m9-m10-m11 (85c49bf/20b5402).
- **Data de encerramento:** `2026-12-22T08:14:48-03:00`
- **Intervenção do fundador:** Não — Corrigido e verificado em claude/m11-central-conhecimento e claude/integracao-m9-m10-m11.

### PEND-CLD-002 — Claude (MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `claude/knowledge / knowledge/claude/ESTADO_ATUAL.json e leitura.json`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `d31f40da7ae5fd6a769ab1cb54994865cfcbebd4`
- **Evidência original:** leitura.json e sincronizacao.json divergiam sobre o último commit lido da Manu. Em d31f40d e 20b5402, apesar de existir o recibo 2026-12-22-manu-4eedc9fe1bba61c320d4a28ccd8c3d417a5cf6f0.json, ESTADO_ATUAL.json ainda registra ultimo_efetivamente_estudado['manu/knowledge'] = '820bc5e3d112b8fa3426aa35390b1c00aaa3b21c'.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Correção autônoma pelo Claude no gerador de ESTADO_ATUAL.json / leitura.json.

### PEND-CLD-003 — Claude (MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `claude/knowledge / knowledge/ESTADO_ATUAL.md e docs/central/INTEGRACOES_E_LIMITES.md`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `d31f40da7ae5fd6a769ab1cb54994865cfcbebd4`
- **Evidência original:** Contradição antiga saiu, mas em d31f40d/5d654d7/20b5402: (1) ESTADO_ATUAL.md diz 'nenhum estudo de outra branch comprovável' para a Manu apesar de knowledge/manu/leitura.json ter SHA-256; (2) seção do Grok cita f8b14c6 (commit do Claude); (3) INTEGRACOES_E_LIMITES.md ainda afirma que o Grok não tem pasta knowledge/grok/ nem leitura registrada.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Correção autônoma pelo Claude nos scripts de geração do estado e na documentação da central.

### PEND-CLD-004 — Claude (MÉDIA | `DEFEITO_PROGRAMACAO` | `ENCERRADA_COM_EVIDENCIA`)
- **Origem:** `claude/integracao-m9-m10-m11 / .gitattributes e tests/test_eol_congelados.py`
- **Data de identificação:** `2026-12-22T07:47:00-03:00`
- **Commit de referência:** `85c49bffe2814e62505882dc1ece5f7a66fc5cf3`
- **Evidência original:** Arquivos congelados com verificação de hash SHA-256 podiam falhar no Windows com core.autocrlf=true; .gitattributes cobria apenas 3 arquivos.
- **Evidência de correção:** .gitattributes ampliado para 14 linhas fixando eol=lf em *.sha256, config/universidade_cargos.json, protocolos M9/AE/M8/prospectivo e knowledge/**, mais e1_fatorial/.gitattributes (* text eol=lf) e tests/test_eol_congelados.py validando checkout limpo com autocrlf=true em claude/integracao-m9-m10-m11 (20b5402).
- **Data de encerramento:** `2026-12-22T08:14:48-03:00`
- **Intervenção do fundador:** Não — Corrigido em claude/integracao-m9-m10-m11 (apenas portar para m11 se usada isoladamente).

### PEND-CLD-005 — Claude (ALTA | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA`)
- **Origem:** `claude/integracao-m9-m10-m11 / M10 McNemar voto cego (Achado A1)`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `85c49bffe2814e62505882dc1ece5f7a66fc5cf3`
- **Evidência original:** Relatório M10 publicava apenas McNemar p=0,125 (com fusão de acertos) sem registrar p=0,03125 no voto cego (6×0 sem correção; não significativo sob Holm sobre 5 contrastes).
- **Evidência de correção:** Adicionado research/homologacao/inteligencia_coletiva/ic_voto_cego_mcnemar.py e nota explícita em docs/homologacao/M9_EVOLUCAO_COGNITIVA.md em claude/integracao-m9-m10-m11 (85c49bf/20b5402).
- **Data de encerramento:** `2026-12-22T08:10:33-03:00`
- **Intervenção do fundador:** Não — Documentado e reproduzível sem chamadas pagas.

### PEND-CLD-006 — Fundador (MÉDIA | `OPERACIONAL` | `LIMITACAO_ESTRUTURAL`)
- **Origem:** `main / .github/workflows/conhecimento-sync.yml (Achado A3)`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `20b5402c990b72bcd0e2f8d9d2fa4eeb5fcb1003`
- **Evidência original:** O workflow conhecimento-sync.yml não existe na branch main (nem em manu/knowledge ou grok/knowledge), impedindo agendamento cron nativo no GitHub Actions.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Sim — Nenhum agente pode alterar a branch main; apenas Isaac Ariel pode decidir e aprovar o merge do workflow para main se desejar cron nativo.

### PEND-CLD-007 — Claude (BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ENCERRADA_COM_EVIDENCIA`)
- **Origem:** `claude/knowledge / knowledge/claude/ESTADO_ATUAL.json (Achado A4)`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `f7a06baa5e85ec4fecfc67c8aec7d1605c3e3abd`
- **Evidência original:** ESTADO_ATUAL.json em f7a06ba registrava timestamp futuro 2026-12-22T03:15:00Z.
- **Evidência de correção:** Substituído por gerado_em_utc='2026-12-22T11:09:05Z' (anterior aos commits de 11:13:53Z e 11:14:19Z) em 5d654d7, d31f40d e 20b5402.
- **Data de encerramento:** `2026-12-22T08:14:19-03:00`
- **Intervenção do fundador:** Não — Corrigido e verificado.

### PEND-CLD-008 — Claude (MÉDIA | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA`)
- **Origem:** `claude/integracao-m9-m10-m11 / docs/homologacao/M9_EVOLUCAO_COGNITIVA.md (Achado A5)`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `85c49bffe2814e62505882dc1ece5f7a66fc5cf3`
- **Evidência original:** M9 afirmava 'o benefício vem da calculadora' sem significância estatística (3×0, p=0,25 no McNemar exato).
- **Evidência de correção:** Adicionada seção 'Nota de reconciliação M9/M10 (22/12/2026, achado A5 da Manu)' em docs/homologacao/M9_EVOLUCAO_COGNITIVA.md (85c49bf/20b5402), reconhecendo que era atribuição não demonstrada.
- **Data de encerramento:** `2026-12-22T08:10:33-03:00`
- **Intervenção do fundador:** Não — Reconciliado com evidência documental.

### PEND-CLD-009 — Claude (ALTA | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA`)
- **Origem:** `claude/e1-fatorial / docs/homologacao/E1_FATORIAL.md`
- **Data de identificação:** `2026-12-22T00:47:00-03:00`
- **Commit de referência:** `3dc949c46f753f83e1bc75307d776da1412eafeb`
- **Evidência original:** Experimento E1 do M10 misturava 3 variáveis no braço B (ordem dos campos, ferramenta calculadora e instrução), impossibilitando atribuição causal.
- **Evidência de correção:** Reformulado em docs/homologacao/E1_FATORIAL.md e research/homologacao/e1_fatorial/e1f_protocolo.json (SHA-256 f35e0d23...2e7f) com 6 braços (subdesenho fatorial 2×2 A/B/C/BC + instrução D/F), análise pré-especificada (permutação por sinal + Holm) e cálculo exato de poder.
- **Data de encerramento:** `2026-12-22T08:14:09-03:00`
- **Intervenção do fundador:** Não — Desenho metodológico corrigido e congelado por hash; execução segue aguardando autorização.

### PEND-CLD-010 — Claude (ALTA | `DIVERGENCIA_CUSTO` | `ABERTA`)
- **Origem:** `claude/e1-fatorial / config/models.yaml e E1_FATORIAL.md §7`
- **Data de identificação:** `2026-12-22T08:27:00-03:00`
- **Commit de referência:** `3dc949c46f753f83e1bc75307d776da1412eafeb`
- **Evidência original:** Orçamento do piloto E1 (US$ 0,026 esperado / US$ 0,053 máx) usa config/models.yaml (claude-haiku-5-5 = US$ 0,10 entrada / US$ 0,50 saída por 1M tokens). Matemática confere com o YAML, mas o tarifário real cobrado pela API Anthropic para esse modelo precisa ser validado antes de qualquer execução (se a tarifa real for US$ 1,00/US$ 5,00, o piloto custa US$ 0,261 esperado / US$ 0,525 máx).
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Sim — Validar preço real da conta Anthropic para o modelo configurado antes de autorizar chamadas pagas do piloto E1.

### PEND-CLD-011 — Claude (MÉDIA | `DEFEITO_PROGRAMACAO` | `ABERTA`)
- **Origem:** `claude/e1-fatorial / docs/homologacao/E1_FATORIAL.md §8`
- **Data de identificação:** `2026-12-22T08:27:00-03:00`
- **Commit de referência:** `3dc949c46f753f83e1bc75307d776da1412eafeb`
- **Evidência original:** O commit 3dc949c prepara protocolo e análise, mas ainda não inclui o script executor com integração à Guarda (pago_t.py), conferência obrigatória de e1f_protocolo.sha256 e isolamento stateless entre braços.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Claude pode implementar e testar o executor em modo dry-run (0 chamadas pagas) antes da autorização de execução.

### PEND-CLD-012 — Claude (MÉDIA | `DIVERGENCIA_CUSTO` | `ABERTA`)
- **Origem:** `claude/controladoria-financeira / documentos de custo fixo`
- **Data de identificação:** `2026-12-22T07:58:00-03:00`
- **Commit de referência:** `5b85d4d9882d667211747af4135a3b8a6209b50a`
- **Evidência original:** Domínio palaciodigital.tech (R$ 27,76/mês) voltou a ser somado em custos fixos apesar de a fase 24-M registrar que não serve à produção; renovação Hostinger KVM 2 registrada como R$ 108,99/mês diverge da renovação pública atual (R$ 77,99/mês).
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Sim — Confirmar valor contratual efetivamente pago na Hostinger KVM 2 e se palaciodigital.tech pertence a outro projeto.

### PEND-GRK-001 — Grok (CRÍTICA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `grok/knowledge / knowledge/grok/auditorias/AUDITORIA_FORENSE.json`
- **Data de identificação:** `2026-12-22T07:52:00-03:00`
- **Commit de referência:** `a2b938021288eb238b06baf1d73040a093fcc8fa`
- **Evidência original:** AUDITORIA_FORENSE.json (commit a2b9380) mantém 'dados_429_operacoes': 'NAO_DISPONIVEIS', contradizendo diretamente RETIFICACAO_FORENSE.md (69dd038) e RETIFICACAO_02.md (53a646c) publicadas pelo próprio Grok.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Grok deve atualizar AUDITORIA_FORENSE.json na próxima sessão sob demanda.

### PEND-GRK-002 — Grok (ALTA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `grok/knowledge / 23 de 25 arquivos em knowledge/grok/`
- **Data de identificação:** `2026-12-22T07:47:00-03:00`
- **Commit de referência:** `3e2a5716c8401bb2e0d0dd4c90f8965ed65fe5f2`
- **Evidência original:** 23 dos 25 arquivos em knowledge/grok/ trazem timestamps no futuro em relação ao commit Git real (ex.: 2026-12-22T12:00:00Z = 09:00 BRT em commits gravados às 08:10 BRT, ~50 minutos adiante).
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Grok deve passar a registrar relógio UTC real no momento da gravação.

### PEND-GRK-003 — Grok (MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `grok/knowledge / knowledge/grok/leitura.json`
- **Data de identificação:** `2026-12-22T08:02:00-03:00`
- **Commit de referência:** `3e2a5716c8401bb2e0d0dd4c90f8965ed65fe5f2`
- **Evidência original:** leitura.json (3e2a571) sobrescreveu o histórico de arquivos examinados (restam apenas 2 itens), não inclui hashes SHA-256 e só referencia claude/integracao-m9-m10-m11 (f8b14c6), omitindo manu/knowledge e claude/knowledge.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Grok deve adotar registro append-only com SHA-256 em leitura.json.

### PEND-GRK-004 — Grok (MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `grok/knowledge / knowledge/grok/pesquisas/INVENTARIO.json`
- **Data de identificação:** `2026-12-22T08:27:00-03:00`
- **Commit de referência:** `7e8ef13`
- **Evidência original:** INVENTARIO.json está congelado desde 7e8ef13 (07:43:16 BRT) listando apenas 3 pesquisas iniciais e omitindo mais de 20 auditorias e pesquisas publicadas posteriormente.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Grok deve atualizar INVENTARIO.json a cada nova publicação.

### PEND-GRK-005 — Grok (MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `grok/knowledge / AUTOPSIA_429.md e TREND_349.md`
- **Data de identificação:** `2026-12-22T07:52:00-03:00`
- **Commit de referência:** `5338a11262425b717df88beeb7a92a0429b65716`
- **Evidência original:** AUTOPSIA_429.md (5338a11) e TREND_349.md (93eeb1c) ainda afirmam ausência de taxas/slippage/resultado bruto individuais nos 429 registros, sem nota de revogação apontando para RETIFICACAO_02.md (53a646c).
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Grok deve adicionar cabeçalho de retificação nos documentos superados preservando o histórico.

### PEND-GRK-006 — Grok (MÉDIA | `LIMITACAO_CIENTIFICA` | `ABERTA`)
- **Origem:** `grok/knowledge / knowledge/grok/pesquisas/HIPOTESES_INEDITAS.json (H-TREND-02)`
- **Data de identificação:** `2026-12-22T08:02:00-03:00`
- **Commit de referência:** `a850022996217cc32143a622782d5fa6c4179db0`
- **Evidência original:** H-TREND-02 atribui genericamente perdas às recompras pós-TREND em até 24h, mas a reprodução em OPERACOES_24K.json mostra prejuízo concentrado em <=6h (31 ops, 7 vencedoras, -US$ 138,50) e resultado positivo em >6h..24h (137 ops, 43 vencedoras, +US$ 101,01).
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Refinamento metodológico do horizonte de cooldown (<=6h) sem alterar hipóteses originais.

### PEND-GRK-007 — Grok (BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `grok/knowledge / RELATORIO_INICIAL.md e RELATORIO_COMPLEMENTAR_2026-12-22.md`
- **Data de identificação:** `2026-12-22T07:47:00-03:00`
- **Commit de referência:** `91acf94651494288b2f437e06416cac3675381ca`
- **Evidência original:** Repete p=0,125 no McNemar sem mencionar voto cego (p=0,03125), não cita a fonte Coin Metrics (SplyExNtv) já registrada pela Manu em H-20261221-02 e não identificou a mistura de variáveis no E1 original.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Atualizável pelo Grok ao ler manu/knowledge e claude/e1-fatorial.

### PEND-GRK-008 — Grok (INFORMATIVA | `OPERACIONAL` | `LIMITACAO_ESTRUTURAL`)
- **Origem:** `grok/knowledge / PROCEDIMENTO_INICIALIZACAO.md`
- **Data de identificação:** `2026-12-22T07:47:00-03:00`
- **Commit de referência:** `e9c22f6c691fe6ef27c9aa1addc08df0fe1367e9`
- **Evidência original:** Grok opera sob demanda sem monitoramento recorrente automático, o que introduz latência dependente de acionamento humano.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Comportamento documentado no PROTOCOLO_GROK_SOB_DEMANDA.md.

### PEND-MNU-001 — Manu (BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ENCERRADA_COM_EVIDENCIA`)
- **Origem:** `manu/knowledge / Relatório Diário 22/12/2026`
- **Data de identificação:** `2026-12-22T07:45:00-03:00`
- **Commit de referência:** `d7efef45aaf600af86f51646a31c483a230255a6`
- **Evidência original:** Versão inicial do relatório diário de 22/12 atribuiu mínima do BTC de US$ 44.422,60 à madrugada de 22/12 (ocorreu em 21/12 17:25 BRT), misturou 13 corretoras de valores de Hong Kong com corretoras cripto e trouxe 6 itens sem link direto e 1 link 404.
- **Evidência de correção:** Auditoria individual dos 29 itens publicada em manu/knowledge (commit d7efef4) e Canvas atualizado com link direto, horário da informação, horário da consulta e limitações em cada item.
- **Data de encerramento:** `2026-12-22T07:51:00-03:00`
- **Intervenção do fundador:** Não — Corrigido e auditado.

### PEND-MNU-002 — Manu (MÉDIA | `LIMITACAO_CIENTIFICA` | `ABERTA`)
- **Origem:** `manu/knowledge / knowledge/manu/hipoteses/hipoteses.json (H-20261221-02)`
- **Data de identificação:** `2026-12-22T07:51:00-03:00`
- **Commit de referência:** `d7efef45aaf600af86f51646a31c483a230255a6`
- **Evidência original:** Coin Metrics Community API (SplyExNtv) é hoje a única fonte pública, gratuita e auditável adequada para reservas agregadas de BTC em corretoras (DefiLlama exclui Kraken/Coinbase/Upbit/Bithumb/Deribit; Bitbo 404; CoinGlass 500; CryptoQuant exige chave).
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Manu segue buscando segunda fonte pública gratuita sem substituir reservas por proxies inválidos.

### PEND-MNU-003 — Manu (BAIXA | `OPERACIONAL` | `EM_ANDAMENTO`)
- **Origem:** `manu/knowledge / knowledge/manu/sincronizacao/telemetria_autonomia_24h.json`
- **Data de identificação:** `2026-12-22T07:47:00-03:00`
- **Commit de referência:** `0b184dbfa58a7e4d594d5778d280e6a74fed9340`
- **Evidência original:** Janela de observação de 24h (22/12 07:43 BRT -> 23/12 07:43 BRT) em andamento; métricas consolidadas e auditoria de eventos perdidos contra o histórico real do GitHub serão computadas ao final da janela.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Não — Consolidada automaticamente após 23/12/2026 07:43 BRT.

### PEND-MNU-004 — Manu (BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA`)
- **Origem:** `store privado / Biblioteca Histórica Versão A (EVT-002 e campo categoria)`
- **Data de identificação:** `2026-12-22T07:40:00-03:00`
- **Commit de referência:** `privado_fora_github`
- **Evidência original:** Quebra menor de parêntese em ativos_afetados do EVT-002 consolidado; campo categoria presente na Versão A privada permite inferir caso contrário em 3 categorias se entregue sem remoção.
- **Evidência de correção:** Nenhuma (pendência não encerrada)
- **Data de encerramento:** `N/A`
- **Intervenção do fundador:** Sim — Aguarda decisão de Isaac Ariel sobre gerar cópia cega sem o campo categoria antes da entrega privada ao Claude.
