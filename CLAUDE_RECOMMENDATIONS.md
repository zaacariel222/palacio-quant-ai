# CLAUDE_RECOMMENDATIONS — Recomendações para continuidade — Palácio Quant AI

Data: 13/12/2026. Autor: Quant Research Lab (coordenação Muse).
Base: `zaacariel222/palacio-quant-ai`, `main` em `b1ca974` (merge PR #2, integração Lovable).
Branch de pesquisa: `muse/quant-research-lab`, criada em 13/12/2026 a partir de `main b1ca974` (ref `refs/heads/muse/quant-research-lab`).
Frontend informado: `zaacariel222/palacio-quant-ai-9174984f` — leitura via API retornou 404 Not Found em 13/12/2026; não acessível / não verificado.
Branch `claude/escritorio-3d-v2` não aparece na lista verificada de branches — não afirme que existe.

> Nenhum resultado financeiro neste documento é promessa de rentabilidade.
> Tudo o que não foi verificado está marcado como **não verificado**.
> Nenhum código do repositório foi executado neste laboratório; a análise foi
> estática, via API de leitura do GitHub. Ver `SECURITY_REVIEW.md`.

## 1. Como ler as prioridades

- **P0** — medir antes de mudar qualquer coisa; sem isto, qualquer "correção" é chute.
- **P1** — corrigir o que bloqueia a medição ou distorce os resultados.
- **P2** — melhorar o sistema depois que a medição existir.
- **P3** — expandir (novos mercados, novos agentes) só depois de P0–P2.

Cada recomendação traz: evidência, limitação e o que comprovaria o acerto.

## 2. As 10 melhorias com maior potencial

### 1. (P0) Tabular os motivos de WAIT e de veto antes de "corrigir o WAIT"
- **Evidência:** `LOSS_INVESTIGATION.md` H13 é a hipótese mais suportada:
  MAGNUS decide WAIT sem IA + CHALLENGER/SENTINEL vetam + motor de risco
  veta (cotação > 60 s, volatilidade, expiração 60 s/5 s, *cooldown* de 240 min).
  Uma compra exige que tudo passe ao mesmo tempo. Ver também H1, H14, H15, H21.
- **Limitação:** a ocorrência real de cada motivo é **não verificada** — não foram
  lidos fills, atas ou banco em execução.
- **Ação:** registar `risk_reasons` por ciclo, com contagem por motivo, e separar
  WAIT por sinal (proteção legítima) de WAIT por falha de dados (falha operacional).
- **Comprovação:** distribuição de motivos por ciclo; se um motivo dominar, ele é o alvo.

### 2. (P0) Ligar o `scorecard` às decisões — medir cada agente, ou admitir que não se mede
- **Evidência:** `AGENT_AUDIT.md` / `AGENTS_PERFORMANCE.md`: o `scorecard`
  existe, mas não alimenta nenhuma decisão e nenhum agente é ponderado ou
  silenciado por mau desempenho. Sem logs/atas/relatórios do AUDITOR nos
  arquivos lidos, todo desempenho está marcado como **não verificado**.
- **Limitação:** mínimo de 30 sinais julgados para "conclusivo" (ver
  `LOSS_INVESTIGATION.md` H11/H24); abaixo disso, qualquer ranking é ruído.
- **Ação:** alimentar o `scorecard` com fills/atas, por regime, e publicar o
  quadro por agente antes de qualquer ablação em produção.
- **Comprovação:** `scorecard` por regime com n ≥ 30 por agente.

### 3. (P0) Unificar a contabilidade: simulação, backtest e `scorecard` com os mesmos custos
- **Evidência:** `LOSS_INVESTIGATION.md` H26: simulação tem stop/take e risco,
  mas não spread nem teto de volume; backtest tem spread e teto, mas não
  stop/take nem risco; `scorecard` é bruto, sem custos. H7/H18: ida-e-volta
  ~0,3% na simulação, sem spread. Qualquer "rentabilidade" que misture estas
  fontes distorce o resultado.
- **Limitação:** valores de spread/volume reais da Binance são **não verificados**
  neste laboratório.
- **Ação:** uma única função de custos (taxa + slippage + spread) usada por
  simulação, backtest e `scorecard`; reconciliar PnL soma de trades = variação
  de equity, como já faz a Quant Arena.
- **Comprovação:** teste de reconciliação a passar em simulação e backtest.

### 4. (P1) Ablação de TREND primeiro, depois dos trios redundantes
- **Evidência:** `AGENT_AUDIT.md`: TREND × CHRONOS têm circularidade SMA 10/30
  (TREND sinaliza com SMA 10/30, CHRONOS "testa" SMA 10/30 dentro da amostra,
  MULTIVERSE simula as suas operações). Outras redundâncias: GUARDIAN × CAPITAL
  × SHIELD (três relatórios sobre o mesmo portfólio) e SUPERVISOR × STRATEGIST
  × MAGNUS (três camadas LLM sequenciais, sem implementação lida).
- **Limitação:** ablação proposta, não executada; o pipeline completo
  (`pipeline.py`) não foi lido por esta frente — **não verificado**.
- **Ação:** retirar um agente por vez, nas mesmas condições/dados, medindo
  retorno líquido, drawdown, taxa de acerto e Sharpe — o desenho está em
  `AGENT_AUDIT.md` e `AGENTS_PERFORMANCE.md`.
- **Comprovação:** diferença fora da amostra, com intervalo de confiança.

### 5. (P1) Corrigir a circularidade SMA 10/30 e separar sinal de teste
- **Evidência:** ver item 4. Uma única estratégia (SMA 10/30) é, ao mesmo tempo,
  sinal, teste e simulação — ver `LOSS_INVESTIGATION.md` H6.
- **Limitação:** o efeito quantitativo dessa circularidade é **não verificado**.
- **Ação:** CHRONOS só testa estratégias fora da amostra e com parâmetros
  fixados antes do teste; MULTIVERSE só simula o que CHRONOS aprovou.
- **Comprovação:** resultado OOS sem o parâmetro testado no mesmo período.

### 6. (P1) Hard gates: LLM nunca toca na trade; decisão com tese, Signal e ledger
- **Evidência:** `MARKET_RESEARCH.md` / `RESEARCH_RESULTS.md`: lição central
  dos projetos internacionais — LLMs formam visões e narram; código
  determinístico dimensiona e executa, com hard gates que nenhum agente pode
  anular. TradingAgents e AI Hedge Fund usam debate/Signal comum; LEAN e
  NautilusTrader usam RiskEngine determinístico.
- **Limitação:** a arquitetura atual de gates no Palácio é apenas parcialmente
  verificada estaticamente; a conexão ao vivo com Claude/Grok/OpenAI/Gemini
  é **não verificada** (só Claude tem rota por agente + preço registado).
- **Ação:** cada decisão regista tese, Signal e ledger; nenhum agente anula
  um hard gate; chamadas pagas só com autorização e orçamento registado.
- **Comprovação:** auditoria de 100% das decisões com tese + Signal + ledger.

### 7. (P1) Memória experimental por decisão, sem promoção automática
- **Evidência:** desenho em `LOSS_INVESTIGATION.md` §7: registo por decisão com
  informações disponíveis no momento (congeladas, anti-lookahead), agentes
  favoráveis/contrários, resultado posterior (sinal a 24 candles + PnL),
  causa provável com confiança declarada, condições de mercado e lições.
- **Limitação:** desenho proposto, não implementado; lookahead tem defesas
  fortes e testadas no código lido (H23), mas a memória ainda não existe.
- **Ação:** implementar o registo na branch de pesquisa primeiro; promoção ao
  sistema oficial só com critérios cumulativos + revisão humana + aprovação
  do proprietário.
- **Comprovação:** conseguir reconstruir qualquer decisão passada sem vazamento
  de informação futura.

### 8. (P2) Validar na Quant Arena antes de adotar qualquer estratégia
- **Evidência:** `QUANT_ARENA.md`, `STRATEGY_COMPARISON.md`,
  `SCIENTIFIC_VALIDATION.md` e código em `quant-arena/` (31 testes, todos
  passaram, 0,565 s, verificado pelo coordenador em 13/12/2026; experimento
  reproduzido). Conclusão expressa: **nenhuma estratégia mostrou vantagem
  estatística após custos nestes testes sintéticos — a arena não tem vencedor
  nesta rodada.** Em C (queda), o caixa (0,00%) supera todas as ativas no OOS;
  em A, buy-and-hold (+14,36% OOS) é artefato do drift sintético; em B, todos
  os ICs 95% incluem zero.
- **Limitação:** dados sintéticos determinísticos, não dados reais; Monte Carlo,
  reserva de dados inéditos, p-valores formais e sensibilidade a parâmetros
  estão marcados como **não verificados** / não calculados.
- **Ação:** nenhuma estratégia entra no sistema oficial sem superar caixa e
  buy-and-hold fora da amostra, em todos os períodos, com IC sem zero e
  consistência walk-forward — e depois com dados reais da Binance, fora da amostra.
- **Comprovação:** relatório da arena com os mesmos critérios, em dados reais.

### 9. (P2) Auditoria de dados antes de qualquer novo mercado
- **Evidência:** `REAL_DATA_AUDIT.md` e `DATA_QUALITY.md`: fonte Binance
  pública, validação/autenticidade, cache/rate limit, completude, atraso,
  duplicação, consistência, rastreabilidade. TTL de 30 min e notícias até 24 h
  (H21) deixam o contexto desatualizado.
- **Limitação:** ocorrência real de atrasos/duplicações é **não verificada**;
  fornecedores de ações/ETFs/índices não foram contratados nem verificados
  individualmente neste laboratório.
- **Ação:** antes de expandir para ações brasileiras/americanas, ETFs,
  criptomoedas e índices, fechar o contrato de dados (origem, horário, ativo,
  período, estado de atualização) e o controlo de qualidade por fonte.
  Ver o apêndice de contratos 3D em `PROJECT_RECOVERY.md`.
- **Comprovação:** relatório de qualidade por fonte, com limiares e alertas.

### 10. (P2) Consolidar os 24 agentes para 3 camadas + 8 especialistas de pesquisa
- **Evidência:** `AGENT_AUDIT.md`: 6 com IA real por desenho (conexão ao vivo
  **não verificada**), 9 matemáticos, 4 estatísticos, 5 por regras
  determinísticas, 5 (+1 parcial) só com configuração nos arquivos lidos.
  Os 8 novos especialistas (25 SHERLOCK, 26 DARWIN, 27 ARGUS, 28 TEMPEST,
  29 REGIME, 30 VALIDATOR, 31 COST, 32 JUDGE) foram verificados como novos:
  `search_code` retornou 0 e `config/agents/` tem exatamente 24 arquivos.
  Nota: `registry.py:AgentConfig` limita `number` a 1–24 — numerar 25–32
  exigirá alterar o código.
- **Limitação:** a consolidação é proposta, não implementada; custos reais de
  API são estimativas declaradas, não custos medidos.
- **Ação:** manter no sistema oficial só o que a ablação provar que contribui;
  os 8 especialistas ficam só em pesquisa/simulação, sem acesso a credenciais
  e sem alterar o motor de risco oficial.
- **Comprovação:** ablação + `scorecard` por regime (itens 2 e 4).

## 3. O que NÃO fazer

- Não prometer rentabilidade nem usar Sharpe de janela curta como meta
  (TradingAgents 5,60–8,21 em 3 meses é artefato de janela/regime).
- Não selecionar vencedor só pelo maior lucro histórico.
- Não misturar simulação, backtest e frontend numa só "rentabilidade".
- Não executar código do repositório sem análise estática prévia e ambiente
  isolado; não ignorar alertas de segurança (ver `SECURITY_REVIEW.md`).
- Não substituir dado indisponível por valor fictício apresentado como real.
- Não fazer chamadas pagas de API sem autorização, nem usar dinheiro real.

## 4. Ordem de trabalho sugerida para o Claude Code (quando o limite renovar)

1. Ler `MUSE_HANDOFF.md` e `CLAUDE_HANDOFF.md` (neste diretório).
2. Medir: `risk_reasons` + `scorecard` por regime (itens 1–2).
3. Unificar custos e reconciliar PnL (item 3).
4. Ablação de TREND e dos trios redundantes (item 4).
5. Só depois: hard gates, memória experimental e validação na Arena (itens 6–8).
6. Expansão de mercados e consolidação dos agentes (itens 9–10) por último.

## 5. Documentos de referência

- `SECURITY_REVIEW.md`, `PROJECT_RECOVERY.md`
- `MARKET_RESEARCH.md`, `RESEARCH_RESULTS.md`
- `LOSS_INVESTIGATION.md`, `REAL_DATA_AUDIT.md`, `DATA_QUALITY.md`
- `AGENT_AUDIT.md`, `AGENTS_PERFORMANCE.md`
- `QUANT_ARENA.md`, `STRATEGY_COMPARISON.md`, `SCIENTIFIC_VALIDATION.md`
- `MUSE_HANDOFF.md`, `CLAUDE_HANDOFF.md`
- Código: `quant-arena/` (`arena.py`, `strategies.py`, `metrics.py`, `data.py`,
  `run_experiment.py`, `test_arena.py`, `README.md`)
