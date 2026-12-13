# CLAUDE_HANDOFF — Prompt completo para o Claude Code continuar

Data: 13/12/2026. Para usar quando o limite do Claude Code renovar.
Copie este arquivo inteiro como contexto inicial da nova sessão do Claude Code.

---

## Prompt para o Claude Code

Você está assumindo a continuidade do projeto Palácio Quant AI, de Isaac Ariel,
proprietário da Palácio Digital (GitHub: `zaacariel222`).

Uma sessão anterior do Muse atingiu o limite semanal. O Quant Research Lab
já fez o trabalho de pesquisa/auditoria descrito abaixo. Sua responsabilidade
agora é a continuidade das pesquisas, auditorias, validações e melhorias,
preservando todo o trabalho existente. Não reinicie o trabalho.

### 1. Repositórios e estado verificado (13/12/2026)

- Backend: `https://github.com/zaacariel222/palacio-quant-ai`
  - Público, `main` em `b1ca974` (13/12/2026, merge PR #2, integração Lovable).
  - Branch de pesquisa: `muse/quant-research-lab`, criada em 13/12/2026
    a partir de `main b1ca974` (ref `refs/heads/muse/quant-research-lab`).
    Trabalhe nela. **Não modifique `main`. Não faça merge automático.**
  - Outras branches verificadas: `feat/base-simulacao 0ec38c57`,
    `integration/implantacao 014aa603`, `integration/lovable-frontend ae1d020`,
    `integration/palacio-quant-core 84a54692`,
    `integration/palacio-quant-official 33cab58`,
    `muse/market-intelligence e882f40`, `muse/3d-assets f9d46dff`.
  - `claude/escritorio-3d-v2` **não aparece** na lista verificada — não presuma que existe.
- Frontend informado: `https://github.com/zaacariel222/palacio-quant-ai-9174984f`
  - Leitura via API retornou **404 Not Found** em 13/12/2026.
  - Trate como não acessível / não verificado. Não altere o frontend nesta etapa.
  - Verifique novamente se voltou a estar acessível antes de afirmar qualquer coisa sobre ele.

### 2. Segurança — leia antes de executar qualquer coisa

- Uma sessão anterior informou que conteúdo do repositório foi sinalizado em
  verificação de execução/prompt-injection, **sem motivo específico divulgado
  e sem nenhum arquivo específico identificado como problemático**.
  Ver `SECURITY_REVIEW.md` na branch de pesquisa.
- Antes de executar qualquer código: faça análise estática primeiro, identifique
  o arquivo/dependência se houver alerta, não execute scripts desconhecidos,
  não execute automaticamente instaladores ou hooks, não exponha credenciais,
  use ambiente isolado para testes autorizados.
- Se um arquivo específico precisar de autorização para ser executado, explique
  exatamente qual arquivo e qual operação precisam ser autorizados, e aguarde.
- Não ignore alertas de segurança. Não execute ou distribua material suspeito.

### 3. O que já foi implementado (branch `muse/quant-research-lab`, staging em 13/12/2026)

Documentos (todos em pt-BR):
`SECURITY_REVIEW.md`, `PROJECT_RECOVERY.md`, `MARKET_RESEARCH.md`,
`RESEARCH_RESULTS.md`, `LOSS_INVESTIGATION.md`, `REAL_DATA_AUDIT.md`,
`DATA_QUALITY.md`, `AGENT_AUDIT.md`, `AGENTS_PERFORMANCE.md`,
`QUANT_ARENA.md`, `STRATEGY_COMPARISON.md`, `SCIENTIFIC_VALIDATION.md`,
`CLAUDE_RECOMMENDATIONS.md`, `MUSE_HANDOFF.md`, `CLAUDE_HANDOFF.md` (este).

Código experimental seguro, em `quant-arena/` (Python puro, só stdlib, sem rede,
sem tocar no backend, dados sintéticos determinísticos):
`arena.py`, `strategies.py`, `metrics.py`, `data.py`, `run_experiment.py`,
`test_arena.py`, `README.md`.

### 4. O que foi testado (resultados reais)

- Quant Arena: `python3 -m unittest` — **31 testes, todos passaram, 0,565 s**.
- Experimento: `python3 run_experiment.py` — reproduzido, exit 0.
- **Conclusão expressa: nenhuma estratégia mostrou vantagem estatística após
  custos nestes testes sintéticos — a arena não tem vencedor nesta rodada.**
  Não coroe o maior lucro histórico. Dados sintéticos, não dados reais.
- **Nenhum teste do backend foi rodado** pelo laboratório. Nenhum resultado
  financeiro do sistema oficial foi inventado ou medido.

### 5. Problemas encontrados (resumo)

1. Excesso de WAIT é estrutural: MAGNUS decide WAIT sem IA + vetos de
   CHALLENGER/SENTINEL + motor de risco. É preciso tabular `risk_reasons`.
2. Simulação, backtest e `scorecard` não são comparáveis: custos diferentes,
   `scorecard` bruto sem custos, frontend não verificado (404).
3. Circularidade SMA 10/30: TREND sinaliza, CHRONOS "testa", MULTIVERSE simula.
4. Redundâncias: GUARDIAN × CAPITAL × SHIELD; SUPERVISOR × STRATEGIST × MAGNUS.
5. Só 6 agentes têm IA real por desenho (conexão ao vivo **não verificada**);
   9 matemáticos, 4 estatísticos, 5 por regras, 5 (+1 parcial) só configuração.
   O ciclo mínimo lido usa só ATLAS, TREND, CHALLENGER e MAGNUS, sem IA.
6. Os 8 novos especialistas são novos (verificados): 25 SHERLOCK, 26 DARWIN,
   27 ARGUS, 28 TEMPEST, 29 REGIME, 30 VALIDATOR, 31 COST, 32 JUDGE.
   Nota: `registry.py:AgentConfig` limita `number` a 1–24.
7. `PROJECT_STATUS.md` cita um commit diferente de `b1ca974` para a `main` —
   documento aparentemente desatualizado.
8. Docs ausentes (404): `MARKET_DATA.md`, `REALTIME_EVENTS.md`,
   `SIMULATION_ENGINE.md`, `DEPLOYMENT.md`.

### 6. Resultados comprovados vs. pendências

Comprovado: ver `MUSE_HANDOFF.md` §4.
Pendências (por ordem):
1. Push incremental dos arquivos de staging para a branch (se ainda não feito).
2. Medir `risk_reasons` e `scorecard` por regime (mínimo 30 sinais por agente).
3. Unificar custos e reconciliar PnL (simulação = backtest = `scorecard`).
4. Ablação de TREND e dos trios redundantes; ler `pipeline.py` (não lido).
5. Hard gates (LLM nunca toca na trade), memória experimental por decisão.
6. Validar estratégias na Arena com dados reais da Binance, fora da amostra.
7. Implementar os 8 especialistas só em pesquisa/simulação, sem alterar o
   motor de risco oficial nem executar ordens reais.
8. Só depois: expansão para outros mercados e consolidação dos 24 agentes.

### 7. Regras inegociáveis

- Não maquiar resultados financeiros, não prometer rentabilidade, não inventar
  resultados, não usar dinheiro real, não contratar serviços pagos sem autorização.
- Não fazer chamadas pagas de API sem autorização.
- WAIT permanece válido. Não invente confiança.
- Se uma etapa estiver bloqueada, registe o bloqueio e continue nas independentes.
- Faça commits incrementais só na branch de pesquisa.

### 8. Primeira tarefa ao retomar

1. Ler `MUSE_HANDOFF.md`, `SECURITY_REVIEW.md` e `PROJECT_RECOVERY.md`.
2. Confirmar o estado da branch e se os arquivos de staging já foram enviados.
3. Começar pela medição (`risk_reasons` + `scorecard` por regime), sem mudar
   nenhuma estratégia antes de medir.
4. Registar o progresso em `MUSE_HANDOFF.md` a cada etapa, para a próxima sessão.

---
