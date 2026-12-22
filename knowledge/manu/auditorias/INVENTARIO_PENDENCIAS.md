# Inventário Central de Pendências — Palácio Quant AI (v1.1)

- **Atualizado em:** 22/12/2026, 08:37 BRT (`2026-12-22T11:37:00Z`)
- **Total:** 26 pendências | **Abertas:** 15 | **Encerradas com evidência:** 8 | **Em andamento:** 1 | **Limitação estrutural:** 2
- **Por gravidade:** CRÍTICA=1, ALTA=6, MÉDIA=13, BAIXA=5, INFORMATIVA=1
- **Separação rigorosa por tipo:** Defeitos de programação=4, Limitações científicas=6, Inconsistências documentais=11, Divergências de custo=2, Operacionais=3

## Mudanças nesta revisão (v1.0 → v1.1)
- **`PEND-GRK-001` ENCERRADA COM EVIDÊNCIA:** `AUDITORIA_FORENSE.json` atualizado em `256432c`/`6576017` para `"dados_429_operacoes": "DISPONIVEIS"`.
- **`PEND-GRK-009` ABERTA (`DEFEITO_PROGRAMACAO`, `ALTA`):** `calcular_mae_mfe.py` segue retornando `None` (`janela_invalida`) para 100% das 429 operações reais mesmo após `8703566` (autodeclaração de correção rejeitada).
- **`PEND-GRK-010` ABERTA (`LIMITACAO_CIENTIFICA`, `MÉDIA`):** ausência de reprodução independente da trajetória das 429 operações e divergência de cobertura/métricas em `reconstruir_candles.py` / `calcular_mae_mfe.py`.
- **`PEND-GRK-002`, `003`, `004` atualizadas até `bcff2be`:** 28/44 arquivos com timestamp futuro; `leitura.json` sobrescrito novamente (3 arquivos, preso em `f8b14c6`); `INVENTARIO.json` congelado desde `07:43 BRT`.

## Tabela Completa

| ID | Responsável | Tipo | Gravidade | Situação | Commit ref. | Origem | Intervenção Fundador |
|---|---|---|---|---|---|---|---|
| `PEND-CLD-001` | Claude | `DEFEITO_PROGRAMACAO` | **ALTA** | `ENCERRADA_COM_EVIDENCIA` | `f8b14c6` | claude/m11-central-conhecimento / .github/workflows/conhecimento-sync.yml | Não |
| `PEND-CLD-002` | Claude | `INCONSISTENCIA_DOCUMENTAL` | **MÉDIA** | `ABERTA` | `d31f40d` | claude/knowledge / knowledge/claude/ESTADO_ATUAL.json e leitura.json | Não |
| `PEND-CLD-003` | Claude | `INCONSISTENCIA_DOCUMENTAL` | **MÉDIA** | `ABERTA` | `d31f40d` | claude/knowledge / knowledge/ESTADO_ATUAL.md e docs/central/INTEGRACOES_E_LIMITES.md | Não |
| `PEND-CLD-004` | Claude | `DEFEITO_PROGRAMACAO` | **MÉDIA** | `ENCERRADA_COM_EVIDENCIA` | `85c49bf` | claude/integracao-m9-m10-m11 / .gitattributes e tests/test_eol_congelados.py | Não |
| `PEND-CLD-005` | Claude | `LIMITACAO_CIENTIFICA` | **ALTA** | `ENCERRADA_COM_EVIDENCIA` | `85c49bf` | claude/integracao-m9-m10-m11 / M10 McNemar voto cego (Achado A1) | Não |
| `PEND-CLD-006` | Fundador | `OPERACIONAL` | **MÉDIA** | `LIMITACAO_ESTRUTURAL` | `20b5402` | main / .github/workflows/conhecimento-sync.yml (Achado A3) | Sim |
| `PEND-CLD-007` | Claude | `INCONSISTENCIA_DOCUMENTAL` | **BAIXA** | `ENCERRADA_COM_EVIDENCIA` | `f7a06ba` | claude/knowledge / knowledge/claude/ESTADO_ATUAL.json (Achado A4) | Não |
| `PEND-CLD-008` | Claude | `LIMITACAO_CIENTIFICA` | **MÉDIA** | `ENCERRADA_COM_EVIDENCIA` | `85c49bf` | claude/integracao-m9-m10-m11 / docs/homologacao/M9_EVOLUCAO_COGNITIVA.md (Achado A5) | Não |
| `PEND-CLD-009` | Claude | `LIMITACAO_CIENTIFICA` | **ALTA** | `ENCERRADA_COM_EVIDENCIA` | `3dc949c` | claude/e1-fatorial / docs/homologacao/E1_FATORIAL.md | Não |
| `PEND-CLD-010` | Claude | `DIVERGENCIA_CUSTO` | **ALTA** | `ABERTA` | `3dc949c` | claude/e1-fatorial / config/models.yaml e E1_FATORIAL.md §7 | Sim |
| `PEND-CLD-011` | Claude | `DEFEITO_PROGRAMACAO` | **MÉDIA** | `ABERTA` | `3dc949c` | claude/e1-fatorial / docs/homologacao/E1_FATORIAL.md §8 | Não |
| `PEND-CLD-012` | Claude | `DIVERGENCIA_CUSTO` | **MÉDIA** | `ABERTA` | `5b85d4d` | claude/controladoria-financeira / documentos de custo fixo | Sim |
| `PEND-GRK-001` | Grok | `INCONSISTENCIA_DOCUMENTAL` | **CRÍTICA** | `ENCERRADA_COM_EVIDENCIA` | `a2b9380` | grok/knowledge / knowledge/grok/auditorias/AUDITORIA_FORENSE.json | Não |
| `PEND-GRK-002` | Grok | `INCONSISTENCIA_DOCUMENTAL` | **ALTA** | `ABERTA` | `bcff2be` | grok/knowledge / 23 de 25 arquivos em knowledge/grok/ | Não |
| `PEND-GRK-003` | Grok | `INCONSISTENCIA_DOCUMENTAL` | **MÉDIA** | `ABERTA` | `bcff2be` | grok/knowledge / knowledge/grok/leitura.json | Não |
| `PEND-GRK-004` | Grok | `INCONSISTENCIA_DOCUMENTAL` | **MÉDIA** | `ABERTA` | `bcff2be` | grok/knowledge / knowledge/grok/pesquisas/INVENTARIO.json | Não |
| `PEND-GRK-005` | Grok | `INCONSISTENCIA_DOCUMENTAL` | **MÉDIA** | `ABERTA` | `5338a11` | grok/knowledge / AUTOPSIA_429.md e TREND_349.md | Não |
| `PEND-GRK-006` | Grok | `LIMITACAO_CIENTIFICA` | **MÉDIA** | `ABERTA` | `a850022` | grok/knowledge / knowledge/grok/pesquisas/HIPOTESES_INEDITAS.json (H-TREND-02) | Não |
| `PEND-GRK-007` | Grok | `INCONSISTENCIA_DOCUMENTAL` | **BAIXA** | `ABERTA` | `91acf94` | grok/knowledge / RELATORIO_INICIAL.md e RELATORIO_COMPLEMENTAR_2026-12-22.md | Não |
| `PEND-GRK-008` | Grok | `OPERACIONAL` | **INFORMATIVA** | `LIMITACAO_ESTRUTURAL` | `e9c22f6` | grok/knowledge / PROCEDIMENTO_INICIALIZACAO.md | Não |
| `PEND-MNU-001` | Manu | `INCONSISTENCIA_DOCUMENTAL` | **BAIXA** | `ENCERRADA_COM_EVIDENCIA` | `d7efef4` | manu/knowledge / Relatório Diário 22/12/2026 | Não |
| `PEND-MNU-002` | Manu | `LIMITACAO_CIENTIFICA` | **MÉDIA** | `ABERTA` | `d7efef4` | manu/knowledge / knowledge/manu/hipoteses/hipoteses.json (H-20261221-02) | Não |
| `PEND-MNU-003` | Manu | `OPERACIONAL` | **BAIXA** | `EM_ANDAMENTO` | `0b184db` | manu/knowledge / knowledge/manu/sincronizacao/telemetria_autonomia_24h.json | Não |
| `PEND-MNU-004` | Manu | `INCONSISTENCIA_DOCUMENTAL` | **BAIXA** | `ABERTA` | `privado` | store privado / Biblioteca Histórica Versão A (EVT-002 e campo categoria) | Sim |
| `PEND-GRK-009` | Grok | `DEFEITO_PROGRAMACAO` | **ALTA** | `ABERTA` | `8703566` | grok/knowledge / knowledge/grok/pesquisas/calcular_mae_mfe.py | Não |
| `PEND-GRK-010` | Grok | `LIMITACAO_CIENTIFICA` | **MÉDIA** | `ABERTA` | `bcff2be` | grok/knowledge / AUDITORIA_MAE_MFE_GESTOR.md e reconstruir_candles.py | Não |
