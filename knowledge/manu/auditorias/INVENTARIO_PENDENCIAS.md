# Inventário Central de Pendências — Palácio Quant AI (v1.2 — Sanitizado)

- **Atualizado em:** `2026-12-22T09:00:00-03:00` (`2026-12-22T12:00:00Z`) | **Autor:** Manu
- **Total:** `27` pendências | **Por situação:** `{"ENCERRADA_COM_EVIDENCIA":8,"ABERTA":16,"LIMITACAO_ESTRUTURAL":2,"EM_ANDAMENTO":1}`
- **Por responsável:** `{"Claude":11,"Fundador":1,"Grok":10,"Manu":4,"ChatGPT":1}`
- **Regra:** Nenhuma inteligência (Claude, Grok ou ChatGPT) está dispensada de auditoria; nenhuma pendência é encerrada por mera declaração do autor.

| ID | Responsável | Gravidade | Tipo | Situação | Origem |
|---|---|---|---|---|---|
| `PEND-CLD-001` | Claude | ALTA | `DEFEITO_PROGRAMACAO` | `ENCERRADA_COM_EVIDENCIA` | claude/m11-central-conhecimento / .github/workflows/conhecimento-sync.yml |
| `PEND-CLD-002` | Claude | MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | claude/knowledge / knowledge/claude/ESTADO_ATUAL.json e leitura.json |
| `PEND-CLD-003` | Claude | MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | claude/knowledge / knowledge/ESTADO_ATUAL.md e docs/central/INTEGRACOES_E_LIMITES.md |
| `PEND-CLD-004` | Claude | MÉDIA | `DEFEITO_PROGRAMACAO` | `ENCERRADA_COM_EVIDENCIA` | claude/integracao-m9-m10-m11 / .gitattributes e tests/test_eol_congelados.py |
| `PEND-CLD-005` | Claude | ALTA | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA` | claude/integracao-m9-m10-m11 / M10 McNemar voto cego (Achado A1) |
| `PEND-CLD-006` | Fundador | MÉDIA | `OPERACIONAL` | `LIMITACAO_ESTRUTURAL` | main / .github/workflows/conhecimento-sync.yml (Achado A3) |
| `PEND-CLD-007` | Claude | BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ENCERRADA_COM_EVIDENCIA` | claude/knowledge / knowledge/claude/ESTADO_ATUAL.json (Achado A4) |
| `PEND-CLD-008` | Claude | MÉDIA | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA` | claude/integracao-m9-m10-m11 / docs/homologacao/M9_EVOLUCAO_COGNITIVA.md (Achado A5) |
| `PEND-CLD-009` | Claude | ALTA | `LIMITACAO_CIENTIFICA` | `ENCERRADA_COM_EVIDENCIA` | claude/e1-fatorial / docs/homologacao/E1_FATORIAL.md |
| `PEND-CLD-010` | Claude | ALTA | `DIVERGENCIA_CUSTO` | `ABERTA` | claude/e1-fatorial / config/models.yaml e E1_FATORIAL.md §7 |
| `PEND-CLD-011` | Claude | MÉDIA | `DEFEITO_PROGRAMACAO` | `ABERTA` | claude/e1-fatorial / docs/homologacao/E1_FATORIAL.md §8 |
| `PEND-CLD-012` | Claude | MÉDIA | `DIVERGENCIA_CUSTO` | `ABERTA` | claude/controladoria-financeira / documentos de custo fixo |
| `PEND-GRK-001` | Grok | CRÍTICA | `INCONSISTENCIA_DOCUMENTAL` | `ENCERRADA_COM_EVIDENCIA` | grok/knowledge / knowledge/grok/auditorias/AUDITORIA_FORENSE.json |
| `PEND-GRK-002` | Grok | ALTA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | grok/knowledge / 23 de 25 arquivos em knowledge/grok/ |
| `PEND-GRK-003` | Grok | MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | grok/knowledge / knowledge/grok/leitura.json |
| `PEND-GRK-004` | Grok | MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | grok/knowledge / knowledge/grok/pesquisas/INVENTARIO.json |
| `PEND-GRK-005` | Grok | MÉDIA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | grok/knowledge / AUTOPSIA_429.md e TREND_349.md |
| `PEND-GRK-006` | Grok | MÉDIA | `LIMITACAO_CIENTIFICA` | `ABERTA` | grok/knowledge / knowledge/grok/pesquisas/HIPOTESES_INEDITAS.json (H-TREND-02) |
| `PEND-GRK-007` | Grok | BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | grok/knowledge / RELATORIO_INICIAL.md e RELATORIO_COMPLEMENTAR_2026-12-22.md |
| `PEND-GRK-008` | Grok | INFORMATIVA | `OPERACIONAL` | `LIMITACAO_ESTRUTURAL` | grok/knowledge / PROCEDIMENTO_INICIALIZACAO.md |
| `PEND-MNU-001` | Manu | BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ENCERRADA_COM_EVIDENCIA` | manu/knowledge / Relatório Diário 22/12/2026 |
| `PEND-MNU-002` | Manu | MÉDIA | `LIMITACAO_CIENTIFICA` | `ABERTA` | manu/knowledge / knowledge/manu/hipoteses/hipoteses.json (H-20261221-02) |
| `PEND-MNU-003` | Manu | BAIXA | `OPERACIONAL` | `EM_ANDAMENTO` | manu/knowledge / knowledge/manu/sincronizacao/telemetria_autonomia_24h.json |
| `PEND-MNU-004` | Manu | BAIXA | `INCONSISTENCIA_DOCUMENTAL` | `ABERTA` | store privado / Biblioteca Histórica Versão A (EVT-002 e campo categoria) |
| `PEND-GRK-009` | Grok | ALTA | `DEFEITO_PROGRAMACAO` | `ABERTA` | grok/knowledge / knowledge/grok/pesquisas/calcular_mae_mfe.py |
| `PEND-GRK-010` | Grok | MÉDIA | `LIMITACAO_CIENTIFICA` | `ABERTA` | grok/knowledge / AUDITORIA_MAE_MFE_GESTOR.md e reconstruir_candles.py |
| `PEND-GPT-001` | ChatGPT | MÉDIA | `LIMITACAO_CIENTIFICA` | `ABERTA` | grok/knowledge / knowledge/grok/auditorias/mae_mfe_chatgpt/ (847c2c1, 991c79f, 1ee6d72) |
