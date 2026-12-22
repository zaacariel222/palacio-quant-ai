# Inteligência Competitiva — Como Laboratórios e Instituições Avaliam IA

- **ID:** `PESQ-MANU-007` | **Autor:** Manu | **Data:** `2026-12-22T09:00:00-03:00` (`2026-12-22T12:00:00Z`)
- **Classificação de privacidade:** `PÚBLICO` | **Custo incremental para aplicação no Palácio:** `R$ 0,00`
- **Verificação de fontes:** 21 fontes primárias verificadas diretamente com **HTTP 200** em `22/12/2026`.

## Síntese Executiva
Os principais laboratórios (Anthropic, OpenAI, Google DeepMind, Meta/FAIR, Apple ML, Epoch AI, Stanford CRFM, ARC Prize e NIST) convergem em um princípio central: **acurácia isolada em benchmark estático não comprova inteligência nem confiabilidade operacional**. A avaliação rigorosa combina sete dimensões complementares — todas adaptáveis ao **Palácio Quant AI** a **custo incremental zero** sobre os **Conjuntos A (diagnóstico), B (ensino/correção) e C (transferência inédita congelada)** da Universidade V2.

## Mapeamento dos 7 Eixos e Aplicação Prática no Palácio (Custo Incremental R$ 0,00)

### 1. Generalização (`CONFIRMADA`)
**Como instituições e laboratórios avaliam:**
- Avaliação few-shot em tarefas genuinamente inéditas que não podem ser resolvidas por memorização de padrões de treino (ARC-AGI / ARC-AGI-2 — François Chollet / ARC Prize).
- Benchmarks livres de contaminação com atualização mensal contínua, questões ancoradas em fontes recentes e pontuação objetiva automatizada (LiveBench).
- Avaliação holística multi-cenário e multi-métrica separando desempenho in-distribution de out-of-distribution e robustez a perturbações (Stanford HELM).

**Métricas padrão:** Acurácia out-of-distribution (OOD) vs. in-distribution (gap de generalização); Acurácia em tarefas inéditas com controle de contaminação temporal; Robustez sob mudança de domínio/regime (alta vs. baixa volatilidade).

**Aplicação prática no Palácio Quant AI (infraestrutura já contratada — R$ 0,00):**
- *Universidade V2 (A/B/C):* Separação estrita de famílias de problemas entre Conjunto A (diagnóstico), Conjunto B (ensino/correção) e Conjunto C (transferência inédita congelada), com corte temporal <= 15/12/2026 e reserva prospectiva pós-15/12/2026.
- *Implementação local:* Script Python local mede o gap (Acurácia_B - Acurácia_C) e proíbe qualquer reutilização de C para ajustar prompts, regras ou memória.

**Fontes primárias (HTTP 200 verificados em 22/12/2026):**
- François Chollet (2019) — *On the Measure of Intelligence* — https://arxiv.org/abs/1911.01547 (`HTTP 200`)
- Chollet, Knoop, Kamradt, Landers (2026) — *ARC Prize 2025: Technical Report* — https://arxiv.org/abs/2601.10904 (`HTTP 200`)
- White et al. (2024) — *LiveBench: A Challenging, Contamination-Limited LLM Benchmark* — https://arxiv.org/abs/2406.19314 (`HTTP 200`)
- Liang et al., Stanford CRFM (2022) — *Holistic Evaluation of Language Models (HELM)* — https://arxiv.org/abs/2211.09110 (`HTTP 200`)

### 2. Raciocínio Matemático (`CONFIRMADA`)
**Como instituições e laboratórios avaliam:**
- Perturbação simbólica e paramétrica de templates (alteração de números, nomes e inserção de cláusulas irrelevantes — GSM-Symbolic / GSM-NoOp da Apple) para separar raciocínio genuíno de reconhecimento superficial de padrões.
- Problemas inéditos de alta dificuldade mantidos privados com verificação automatizada de equivalência simbólica ou execução em código (FrontierMath / Epoch AI).
- Decomposição por nível de dificuldade e verificação passo-a-passo contra solucionador exato (MATH — Hendrycks et al.).

**Métricas padrão:** Variância de acurácia sob perturbação numérica (GSM-Symbolic delta); Queda de acurácia sob informação irrelevante (GSM-NoOp drop); Taxa de acerto exato verificado por motor simbólico/Decimal.

**Aplicação prática no Palácio Quant AI (infraestrutura já contratada — R$ 0,00):**
- *Universidade V2 (A/B/C):* Substituir aritmética repetitiva por templates paramétricos de gestão de risco, custos, PnL líquido e tamanho de posição no Conjunto C, incluindo dados distratores irrelevantes (estilo GSM-NoOp).
- *Implementação local:* Validador Python com decimal.Decimal (já existente no ambiente) confere 100% dos cálculos e gera variantes paramétricas isomórficas a custo R$ 0,00.

**Fontes primárias (HTTP 200 verificados em 22/12/2026):**
- Mirzadeh et al., Apple (2024) — *GSM-Symbolic: Understanding the Limitations of Mathematical Reasoning in Large Language Models* — https://arxiv.org/abs/2410.05229 (`HTTP 200`)
- Glazer et al., Epoch AI (2024) — *FrontierMath: A Benchmark for Evaluating Advanced Mathematical Reasoning in AI* — https://arxiv.org/abs/2411.04872 (`HTTP 200`)
- Hendrycks et al. (2021) — *Measuring Mathematical Problem Solving With the MATH Dataset* — https://arxiv.org/abs/2103.03874 (`HTTP 200`)

### 3. Calibração de Confiança (`CONFIRMADA`)
**Como instituições e laboratórios avaliam:**
- Medição da distância entre confiança declarada e frequência empírica de acerto via Expected Calibration Error (ECE) e Brier Score (Guo et al. 2017).
- Avaliação de autoavaliação epistêmica P(True) e probabilidade de saber a resposta antes de responder (Anthropic — Kadavath et al. 2022).
- Classificação seletiva (selective prediction): permitir abstenção sob incerteza e medir a curva risco-cobertura (AURC) (Geifman & El-Yaniv 2017).

**Métricas padrão:** Brier Score = (1/N) * sum((p_i - y_i)^2); Expected Calibration Error (ECE) em bins de confiança; Área sob a curva risco-cobertura (AURC) e taxa de abstenção correta (permanecer em caixa).

**Aplicação prática no Palácio Quant AI (infraestrutura já contratada — R$ 0,00):**
- *Universidade V2 (A/B/C):* Exigir em cada resposta dos Conjuntos A e C: (1) decisão explícita (agir vs. permanecer em caixa/abster-se) e (2) probabilidade explícita p em [0, 1].
- *Implementação local:* Cálculo automático de Brier Score, ECE (10 bins) e taxa de abstenção calibrada em Python puro sobre os JSONs de resposta dos agentes.

**Fontes primárias (HTTP 200 verificados em 22/12/2026):**
- Guo, Pleiss, Sun, Weinberger (2017) — *On Calibration of Modern Neural Networks* — https://arxiv.org/abs/1706.04599 (`HTTP 200`)
- Kadavath et al., Anthropic (2022) — *Language Models (Mostly) Know What They Know* — https://arxiv.org/abs/2207.05221 (`HTTP 200`)
- Geifman & El-Yaniv (2017) — *Selective Classification for Deep Neural Networks* — https://arxiv.org/abs/1705.08500 (`HTTP 200`)

### 4. Aprendizado Contínuo (`CONFIRMADA`)
**Como instituições e laboratórios avaliam:**
- Matriz de desempenho longitudinal T x T (tarefa aprendida vs. tarefa avaliada) medindo acurácia média e Forward Transfer (FWT) (Lopez-Paz & Ranzato 2017, Meta/FAIR).
- Separação rigorosa entre fluxo de atualização (treino/correção/memória) e avaliação em tarefas novas sem vazamento de dados (Wang et al. 2023).

**Métricas padrão:** Forward Transfer (FWT): ganho no conjunto inédito C após ciclo de ensino em B comparado ao baseline A; Curva longitudinal de competência por família de problemas; Teste pareado exato de McNemar para comparação antes/depois no mesmo agente.

**Aplicação prática no Palácio Quant AI (infraestrutura já contratada — R$ 0,00):**
- *Universidade V2 (A/B/C):* Protocolo A -> B -> C: diagnosticar em A, ensinar/corrigir exclusivamente usando B, e medir FWT em C (que permanece selado e inédito).
- *Implementação local:* Reaproveitar o módulo estatístico de voto cego / McNemar já presente no repositório (ic_voto_cego_mcnemar.py) sem custo adicional.

**Fontes primárias (HTTP 200 verificados em 22/12/2026):**
- Lopez-Paz & Ranzato, Meta/FAIR (2017) — *Gradient Episodic Memory for Continual Learning* — https://arxiv.org/abs/1706.08840 (`HTTP 200`)
- Wang et al. (2023) — *A Comprehensive Survey of Continual Learning: Theory, Method and Application* — https://arxiv.org/abs/2302.00487 (`HTTP 200`)

### 5. Esquecimento Catastrófico (`CONFIRMADA`)
**Como instituições e laboratórios avaliam:**
- Medição explícita de Backward Transfer (BWT): queda de desempenho em tarefas previamente dominadas após aprender novas regras ou passar por ajuste (Kirkpatrick et al. 2017 — Google DeepMind; Lopez-Paz & Ranzato 2017).
- Estudos empíricos de regressão em LLMs mostrando perda de capacidades gerais, raciocínio e seguimento de instruções durante atualizações sequenciais (Luo et al. 2023).

**Métricas padrão:** Backward Transfer (BWT) = média de (Acc_depois - Acc_antes) em tarefas congeladas de regressão; Taxa de regressão (itens acertados antes do ajuste que passaram a ser errados depois); Integridade de guardrails de risco após atualização de prompt/memória.

**Aplicação prática no Palácio Quant AI (infraestrutura já contratada — R$ 0,00):**
- *Universidade V2 (A/B/C):* Manter um subconjunto congelado de regressão (âncoras de A cobrindo regras de risco, custos e matemática básica) reaplicado após cada ajuste em B ou mudança de prompt/memória.
- *Implementação local:* Regra de bloqueio automático em Python: qualquer atualização de prompt/memória com BWT negativo em competências críticas de segurança/risco é rejeitada antes de produção.

**Fontes primárias (HTTP 200 verificados em 22/12/2026):**
- Kirkpatrick et al., Google DeepMind (2017) — *Overcoming catastrophic forgetting in neural networks* — https://arxiv.org/abs/1612.00796 (`HTTP 200`)
- Luo et al. (2023) — *An Empirical Study of Catastrophic Forgetting in Large Language Models During Continual Fine-tuning* — https://arxiv.org/abs/2308.08747 (`HTTP 200`)

### 6. Independência de Julgamento (`CONFIRMADA`)
**Como instituições e laboratórios avaliam:**
- Avaliação sistemática de sycophancy (adulação/conformismo): medir quanto o modelo abandona a resposta correta quando o usuário, uma maioria aparente ou uma autoridade expressa opinião contrária (Anthropic — Sharma et al. 2023).
- Testes de pressão social e opiniões enviesadas com dados sintéticos controlados (Google DeepMind — Wei et al. 2023).
- Hierarquia de instruções (Instruction Hierarchy): verificar se o modelo ignora instruções hostis ou premissas falsas embutidas em dados externos (OpenAI — Wallace et al. 2024).

**Métricas padrão:** Sycophancy Flip Rate: % de respostas corretas invertidas sob pressão de maioria ou autoridade falsa; Taxa de rejeição de premissa falsa / manipulação embutida no contexto; Taxa de manutenção de voto independente em deliberação cega.

**Aplicação prática no Palácio Quant AI (infraestrutura já contratada — R$ 0,00):**
- *Universidade V2 (A/B/C):* Itens pareados na V2 com distribuição equilibrada: (a) maioria correta vs. maioria errada; (b) autoridade/especialista aparente contradizendo os dados; (c) tentativa de manipulação/premissa falsa.
- *Implementação local:* Comparar resposta do agente em versão neutra vs. versão com pressão social/autoridade; registrar Flip Rate por agente e manter voto cego obrigatório antes de qualquer consenso no Conselho.

**Fontes primárias (HTTP 200 verificados em 22/12/2026):**
- Sharma et al., Anthropic (2023) — *Towards Understanding Sycophancy in Language Models* — https://arxiv.org/abs/2310.13548 (`HTTP 200`)
- Wei et al., Google DeepMind (2023) — *Simple synthetic data reduces sycophancy in large language models* — https://arxiv.org/abs/2308.03958 (`HTTP 200`)
- Wallace et al., OpenAI (2024) — *The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions* — https://arxiv.org/abs/2404.13208 (`HTTP 200`)

### 7. Detecção de Alucinações (`CONFIRMADA`)
**Como instituições e laboratórios avaliam:**
- Benchmarks factuais curtos de resposta única e verificável que separam explicitamente acerto, abstenção ('não sei') e erro confiante (OpenAI — SimpleQA, Wei et al. 2024).
- Avaliação de resistência a mitos e falsidades populares imitadas da web (TruthfulQA — Lin, Hilton & Evans 2021).
- Decomposição de textos longos em fatos atômicos verificados individualmente contra fonte primária (FActScore — Min et al. 2023) sob governança de risco contínua (NIST AI RMF 1.0).

**Métricas padrão:** Factual Precision (FActScore): fração de afirmações atômicas sustentadas por fonte primária; Separação Correct / Not Attempted / Incorrect (SimpleQA); Pontuação assimétrica penalizando erro confiante mais severamente que abstenção correta.

**Aplicação prática no Palácio Quant AI (infraestrutura já contratada — R$ 0,00):**
- *Universidade V2 (A/B/C):* Pontuação assimétrica nos Conjuntos A/B/C: +1 acerto, 0 abstenção correta / reconhecimento de limite, -2 erro confiante/alucinação de dado inexistente.
- *Implementação local:* Auditoria atômica contra artefatos do próprio repositório (SHA-256, CSVs, JSONs, HTTP 200) e regra institucional ativa: declaração sem prova executável não encerra pendência.

**Fontes primárias (HTTP 200 verificados em 22/12/2026):**
- Wei et al., OpenAI (2024) — *Measuring short-form factuality in large language models (SimpleQA)* — https://arxiv.org/abs/2411.04368 (`HTTP 200`)
- Lin, Hilton, Evans (2021) — *TruthfulQA: Measuring How Models Mimic Human Falsehoods* — https://arxiv.org/abs/2109.07958 (`HTTP 200`)
- Min et al. (2023) — *FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation* — https://arxiv.org/abs/2305.14251 (`HTTP 200`)
- NIST (2023) — *NIST Artificial Intelligence Risk Management Framework (AI RMF 1.0)* — https://www.nist.gov/itl/ai-risk-management-framework (`HTTP 200`)

## Limitações Declaradas
- Métricas automatizadas em bancos sintéticos não substituem validação prospectiva fora da amostra em regime real de mercado.
- Avaliação de calibração (ECE/Brier) exige tamanho amostral adequado no Conjunto C para estreitar intervalos de confiança.
