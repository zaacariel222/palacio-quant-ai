# HANDOFF FINAL — MANU → CLAUDE CODE

- **Autora:** Manu (Analista de Inteligência Externa do Palácio Quant AI)
- **Data/hora:** 22/12/2026, ~09:05 BRT (horário de Brasília, UTC-3)
- **Motivo:** Missão Final de Transferência e Economia de Recursos (diretiva de Isaac Ariel, 22/12/2026), por proximidade do limite da assinatura.
- **Repositório:** `zaacariel222/palacio-quant-ai` — branch `manu/knowledge`, pasta `knowledge/manu/`. Base: `b5c905b`.
- **Classificação:** PÚBLICO SANITIZADO. Nenhum exercício, gabarito, dado confidencial, pessoal ou de outros projetos neste documento.
- **Despesas desta entrega:** R$ 0,00. Produção, `main` e branches de terceiros não foram alteradas. Histórico Git preservado.

Documentos irmãos: [MAPA_DE_CONHECIMENTO.md](MAPA_DE_CONHECIMENTO.md) · [PENDENCIAS_CONSOLIDADAS.json](PENDENCIAS_CONSOLIDADAS.json) · [CONTROLADORIA_FINAL.json](CONTROLADORIA_FINAL.json) · [AUDITORIA_FINAL.md](AUDITORIA_FINAL.md) · [PROXIMAS_ACOES_CLAUDE.md](PROXIMAS_ACOES_CLAUDE.md)

## 1. Estado real do projeto (22/12/2026 ~09:05 BRT)

- **Produção:** `main` parada em `b1ca974` (13/12/2026). Nada do trabalho de conhecimento (Claude, Grok, Manu) foi integrado à `main`. Nenhuma alteração em produção.
- **Rentabilidade:** nenhuma estratégia aprovada. O resultado líquido das 429 operações históricas é **−US$ 743,51**. Os cenários de saída antecipada são **retrospectivos**; o replay causal do Claude (`claude/mae-mfe-vision`) mostra intervalos de confiança que incluem zero para as três regras testadas.
- **E1 (piloto pago do Claude):** **SUSPENSO** por decisão do fundador até preço oficial verificável (`PEND-CLD-010`) e dry-run funcional (`PEND-CLD-011`).
- **Universidade:** V1 (5 pacotes privados) preservada integralmente. A V2 foi autorizada, mas a geração de novos exercícios foi **interrompida** por economia de recursos; só existem rascunhos privados de geradores, sem pacote V2 publicado. O protocolo técnico para o Claude construir/auditar a V2 está em `AUDITORIA_FINAL.md`. Claude atua **exclusivamente como auditor técnico** da Universidade.
- **Pendências:** 27 no total — 8 encerradas com evidência, 16 abertas, 2 limitações estruturais, 1 em andamento (ver reconciliação em `PENDENCIAS_CONSOLIDADAS.json`).
- **Financeiro:** despesa paga auditada R$ 0,00 / US$ 0,00; economia realizada R$ 0,00; incremental indispensável R$ 0,00/mês (cenário A) ou estimado US$ 1,50–2,70/mês (cenário B).
- **Privacidade:** versões atuais dos 2 arquivos CONFIDENCIAL e dos arquivos INTERNOS sanitizadas (`48b3959`, `b5c905b`); 0 segredos ativos nos 3.001 blobs; o histórico Git ainda contém dados de outros projetos e contratuais (risco comercial/privacidade moderado).

## 2. Tudo o que foi produzido pela Manu

### 2.1 No GitHub (`manu/knowledge`, `knowledge/manu/`) — 53 arquivos antes desta entrega + 6 desta entrega
Inventário completo, arquivo por arquivo, em [MAPA_DE_CONHECIMENTO.md](MAPA_DE_CONHECIMENTO.md). Síntese por frente:

| Frente | Principais arquivos | Commits |
|---|---|---|
| Relatórios diários | `relatorios/2026-12-21.{json,md}`, `relatorios/2026-12-22.{json,md}` | `4d925c0`, `d7efef4` |
| Hipóteses | `hipoteses/hipoteses.{json,md}` (H-20261221-01 a 04) | `4d925c0`, `820bc5e` |
| Inventário de pesquisas | `pesquisas/INVENTARIO_PESQUISAS.json` | `b03c551` … `b5c905b` |
| Custos e controladoria | `pesquisas/custos/` (bibliotecas v1/v2/v3, controladoria v2, correção contábil v3, spread real, protocolo spread 14d, custo mensal incremental real) | `4eedc9f`, `b6fb82c`, `63eea08`, `4b139f0`, `48b3959` |
| Sincronização e fiscalização | `leitura.json`, `sincronizacao/*` (recibos Claude/Grok, fiscalização, monitor, telemetria 24 h) | `79df683` … `0d647bd` |
| Auditorias | `auditorias/` (privacidade, E1 fatorial, reauditoria Claude/Grok, inventário de pendências v1.2, MAE/MFE Grok, registro evidência gestor 429, risco do histórico Git, auditoria ChatGPT MAE/MFE) | `0bbec5f` … `b5c905b` |
| Inteligência competitiva | `pesquisas/inteligencia_competitiva_avaliacao_ia_2026-12-22.{json,md}` (PESQ-MANU-007) | `b5c905b` |
| Transferência final | os 6 arquivos desta entrega + `ESTADO_ATUAL.json` atualizado | este commit |

### 2.2 Somente no ambiente privado (store da Manu e `/workspace/palacio-quant-ai/`) — nada disso está no GitHub
- **Universidade V1 — 5 pacotes privados** (`entrega-privada-universidade/`), com hashes SHA-256 completos no mapa.
- Inventário privado da Universidade, biblioteca de 50 eventos históricos e fontes brutas.
- Backup privado pré-sanitização dos 8 arquivos (2 CONFIDENCIAL + 6 INTERNO) com manifesto SHA-256.
- Detalhamento contratual privado de custos (`custos/privado/`).
- Rascunhos de geradores da Universidade V2 (não concluídos, não empacotados).

## 3. Últimos commits por branch (após `git fetch --all --prune`, 22/12/2026 ~09:03 BRT)

| Branch | HEAD remoto | Horário (BRT) | Situação para a Manu |
|---|---|---|---|
| `main` | `b1ca974` | 13/12/2026 00:22 | estudado; sem mudanças |
| `manu/knowledge` | `b5c905b` | 22/12 08:56 | base desta entrega |
| `claude/knowledge` | `a9df339` | 22/12 08:56 | **detectado após o último registro da Manu (`d31f40d`); documentação de pendências lida parcialmente** |
| `claude/m11-central-conhecimento` | `396087f` | 22/12 08:56 | **detectado após `19d1473`; não estudado integralmente** |
| `claude/integracao-m9-m10-m11` | `ef7efbe` | 22/12 08:20 | estudado |
| `claude/mae-mfe-replay` | `47aac4b` | 22/12 08:48 | detectado; não estudado |
| `claude/mae-mfe-vision` | `9a38791` | 22/12 08:59 | **branch nova**; `MAE_MFE_VISION.md` e `mv_comparacao.json` lidos; código e resultados **não reexecutados** |
| `claude/controladoria-financeira` | `5b85d4d` | 22/12 | estudado |
| `claude/e1-fatorial` | `3dc949c` | 22/12 08:14 | estudado; sem mudanças |
| `claude/entrega-final-2` | `f7e4969` | 21/12 | estudado |
| `grok/knowledge` | `90a3ea5` | 22/12 09:03 | estudado até `b80b309`; 5 commits de handoff do Grok (`aaf69bc`..`90a3ea5`, 09:03 BRT) detectados, não estudados; `calcular_mae_mfe.py` inalterado |
| `claude/e1-dryrun` | `b6dbebb` | 22/12 09:03 | branch nova detectada ~09:06 BRT; não estudada integralmente |

Regra mantida: commit apenas detectado **não** é marcado como estudado.

## 4. Estado final das duas rotinas (Missão 5)

- **Rotinas existentes:** (1) relatório diário das 07:00 BRT; (2) Monitor GitHub do Palácio Quant AI (gatilho por evento em `list_branches`).
- **Consumo da franquia:** **não pôde ser determinado** a partir dos registros disponíveis. Pela regra da diretiva ("se consumirem ou se isso não puder ser determinado, pause"), as duas devem ficar **PAUSADAS**.
- **Execução da pausa:** este executor **não tem acesso ao painel de rotinas** e, portanto, **não confirmou a pausa**. O agente principal deve pausar as duas (sem excluir) e confirmar ao fundador. Configurações e históricos devem ser preservados para reativação futura.
- **Consequência:** a partir da pausa não há relatório diário nem monitoramento automático da Manu; o Claude Code assume essas funções conforme `PROXIMAS_ACOES_CLAUDE.md`.

### 4.1 Telemetria de 24 h — fechamento PARCIAL (janela 22/12 07:43 BRT → 23/12 07:43 BRT)

| Métrica | Último registro parcial (`0d647bd`, 08:42 BRT) | Recontagem no Git até ~09:03 BRT |
|---|---|---|
| Commits reais (branches não-Manu, SHAs únicos) | 79 | **88** até ~09:03 BRT (79 registrados + 9 posteriores: `e3e694e`, `325ec59`, `b80b309` em `grok/knowledge`; `19d1473`, `396087f` em `claude/m11-central-conhecimento`; `a9df339` em `claude/knowledge`; `47aac4b`, `d5edd05`, `9a38791` em `claude/mae-mfe-replay`/`mae-mfe-vision`); mais 7 posteriores até ~09:06 BRT: 5 do Grok (`aaf69bc`..`90a3ea5`) e 2 em `claude/e1-dryrun` (`fa12ef6`, `b6dbebb`), não cronometrados |
| Commits próprios em `manu/knowledge` na janela | 12 | 15 |
| Perdidos definitivamente após confronto com o GitHub | 0 | 0 entre os 79 registrados; os 9 posteriores não foram cronometrados |
| Coalescidos pelo polling e recuperados via `git fetch` | 39 | não recalculado |
| Duplicidades | 0 | 0 |
| Latência (amostra cronometrada n=11) | mín. 6 s · mediana 61 s · P95 1.187,4 s · máx. 1.199,9 s | sem novas medições |
| Pendências encerradas na janela | 8 | 8 |

A janela **não foi concluída**: `PEND-MNU-003` permanece `EM_ANDAMENTO`. O relatório final de 24 h pedido (total real, perdidos/recuperados, duplicidades, latências, falhas de sincronização, pendências por responsável, limitações) deve ser produzido pelo sucessor após 23/12/2026 07:43 BRT, **declarando a lacuna de observação** entre a pausa e o fim da janela.

## 5. Hipóteses ainda abertas (originais intactas)

| ID | Enunciado original (resumo) | Classificação inicial | Prazo (BRT) | Resultado |
|---|---|---|---|---|
| H-20261221-01 | Estabilização de fluxos em ETFs spot de BTC acima de +US$ 50M/dia em 3 pregões sinaliza exaustão da venda semanal | PROVÁVEL | 26/12/2026 02:00 | EM ABERTO |
| H-20261221-02 | Cunhagem de 250M USDC e saque de 4.000 BTC da Kraken em 21/12 precedem redução de oferta spot em corretoras em 48 h | ESPECULATIVA | 23/12/2026 18:54 | EM ABERTO |
| H-20261221-03 | Leilão fraco do Treasury de 20 anos (22/12 15:00 BRT) leva US 10Y acima de 5,05% e BTC abaixo de US$ 44.500 | PROVÁVEL | 23/12/2026 00:00 | EM ABERTO |
| H-20261221-04 | Detecção separada de mudança de regime vs. deriva de ruído reduz falsos sinais em semanas de baixa liquidez | PROVÁVEL | 05/01/2027 07:00 | EM ABERTO |

Histórico: 4 em aberto, 0 confirmadas, 0 rejeitadas, 0 inconclusivas, 0 não verificáveis. Critérios não podem ser alterados após conhecer o resultado; reservas de corretoras não podem ser substituídas por proxies.

## 6. Limitações científicas
- Universidade V1: viés de 90% de julgamentos negativos, pistas em metadados, N=10 por competência (IC 95% de 0,49 a 0,94 para 8/10 acertos) — insuficiente para comprovar excelência.
- M9/M10: nenhum aprendizado demonstrado em agente real; ~2,3 opiniões independentes; 98,18% é in-sample.
- Evidência das 429 operações: retrospectiva, com execução idealizada, 190 pares sobrepostos e 13 ambiguidades intrabar; sem validação prospectiva.
- MAE/MFE do Grok: script ainda retorna `None` em 429/429 (`PEND-GRK-009`).
- Reservas de corretoras: fonte pública única (Coin Metrics SplyExNtv) — `PEND-MNU-002`.
- Telemetria: latências baseadas em amostra pequena (n=11) e polling que coalesce rajadas.

## 7. Prazos operacionais
- **23/12/2026 00:00 BRT** — prazo de H-20261221-03.
- **23/12/2026 07:43 BRT** — fim da janela de telemetria de 24 h.
- **23/12/2026 18:54 BRT** — prazo de H-20261221-02.
- **26/12/2026 02:00 BRT** — prazo de H-20261221-01.
- **05/01/2027 07:00 BRT** — prazo de H-20261221-04.
- **14/01/2027** — renovações de infraestrutura.

## 8. Decisões pendentes do fundador
1. Confirmar a pausa das duas rotinas e decidir se/quando reativá-las.
2. Encaminhar ao Claude os pacotes privados da Universidade V1 (Claude = auditor técnico: pode receber 01–05) e autorizar a construção da V2 pelo protocolo.
3. Histórico Git: manter como está (recomendado, pois não há segredo exposto) ou autorizar especificamente limpeza de histórico.
4. Confirmar no painel do fornecedor a revogação da credencial antiga removida do histórico de shell da VPS em 17/12/2026.
5. `PEND-CLD-006`: decidir sobre levar o workflow de sincronização para a `main` (cron nativo).
6. `PEND-CLD-012`: confirmar valor contratual pago da infraestrutura e alocação do item de outro projeto.
7. `PEND-MNU-004`: versão cega dos eventos (sem `categoria`).
8. Manter E1 suspenso até cumprir `PEND-CLD-010` e `PEND-CLD-011`.
