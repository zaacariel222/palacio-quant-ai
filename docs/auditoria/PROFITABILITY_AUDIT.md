> Cópia do relatório mantido no repositório do frontend (`research/PROFITABILITY_AUDIT.md`, branch `research/profitability-audit`), onde estão os dados, o replay do modo local e o laboratório. Os arquivos `research/*.py` e `research/results/backend_*.json` deste repositório são a parte do backend.

# Auditoria de rentabilidade do PALÁCIO QUANT AI — relatório final

Branch `research/profitability-audit` (frontend e backend). Tudo em simulação. Nenhum dinheiro real, nenhuma chamada paga, nenhuma alteração na `main` e nenhuma alteração no código de produção.

Documentos de apoio: `LOSS_INVESTIGATION.md` (operações), `AGENT_QUALITY_REPORT.md` (agentes e IA), `STRATEGY_VALIDATION.md` (estatística, ablação e custos), `DATA_INTEGRITY_REPORT.md` (dados), `research/lab/RELATORIO_LAB.md` (laboratório) e `research/PROTOCOLO.md` (protocolo registrado antes dos dados).

## Resumo em linguagem simples

- O sistema **não tem, hoje, uma vantagem comprovada** sobre o mercado.
- Antes dos custos, o resultado das operações fica em torno de zero.
- Taxa e deslizamento (≈ 0,30% por ida e volta) transformam esse "zero" em prejuízo.
- Além disso, o modo local do site tem um **erro de programação** que o faz parar de comprar depois da primeira operação.
- O backend, sem IA conectada, **nunca opera** e por isso nunca perdeu dinheiro.
- Nenhum agente teve contribuição estatisticamente demonstrada, para o bem ou para o mal, exceto pelos defeitos de código descritos abaixo.

## As 10 perguntas

### 1. Por que o sistema está perdendo?

Não há evidência de que o conselho de agentes saiba escolher boas entradas.
- **Antes dos custos**, o resultado médio por operação tem intervalo de confiança de 95% que inclui zero em todos os períodos e nos dois ativos, nos dois sistemas.
- **Depois dos custos**, fica negativo: o frontend (com a correção) perdeu −1.157,7 USDT em 911 operações simuladas ao longo de 5 anos (2 × 10.000 USDT), e o backend em modo de regras perdeu −2.104,3 USDT em 1.521 operações.
- A taxa de acerto é baixa (27% a 39%) e o ganho médio (≈ 31–34 USDT) não compensa a perda média (≈ 14–20 USDT) depois dos custos.

### 2. Quanto do prejuízo vem dos custos?

**Mais de 100%.**
- **Frontend:** ganho bruto +1.558,8; taxas 1.810,9; deslizamento 905,6; líquido −1.157,7. Sem custos o resultado seria positivo, **mas sem vantagem estatisticamente demonstrada** (o intervalo inclui zero).
- **Backend:** ganho bruto +135,7; taxas 1.493,2; deslizamento 746,5; líquido −2.104,3.
- **Testes de custo:** a diferença entre custo zero e custo real é significativa em todos os casos (p ≤ 0,001); com custos em dobro, todos os casos ficam negativos.

### 3. Existem erros de programação?

Sim. Os dois primeiros foram comprovados; os outros dois são riscos.
1. **CAPITAL / `decide()` (frontend), grave.** O valor permitido passa por texto arredondado a centavos e pode ficar 0,0001% acima do limite de 10%. O motor de risco recusa, e a recusa se repete para sempre enquanto não há posição. Nos dados reais: 2.196 de 2.198 compras recusadas (BTC desenvolvimento). Reproduzido em `src/lib/agents/capital-rounding.audit.test.ts`.
2. **SENTINEL (frontend), moderado.** Conta lacunas nos 499 candles e devolve HALT **antes** de avaliar a posição. Uma única lacuna real da Binance (2023-03-24) deixou o sistema 498 horas em HALT, sem comprar e sem poder encerrar por decisão (só stop/alvo). Nos dados auditados não houve perda por isso, mas o risco existe.
3. **Objeção fixa dos agentes pendentes (frontend), leve.** Cinco agentes sem código ocupam uma das duas vagas de objeção em toda sessão.
4. **Rótulo "fora da amostra" do CHRONOS, leve.** A divisão 70/30 é refeita em cada janela e não é fora da amostra ao longo do tempo.

Os demais cálculos conferem: preço com deslizamento, taxas, custo médio, stop e alvo. Ver `DATA_INTEGRITY_REPORT.md`.

### 4. Quais agentes estão causando problemas?

- **CAPITAL:** pelo defeito do item 3.1.
- **SENTINEL:** pelo desenho do HALT, item 3.2.
- **ORACLE, PULSE, LEVIATHAN, MACRO e NEURAL:** no frontend não executam nada, mas pesam na decisão pela objeção fixa.

Nenhum agente piorou o resultado de forma estatisticamente demonstrada.

### 5. Quais agentes estão contribuindo positivamente?

**Nenhum com evidência estatística** (correção de Holm, α = 5%). O mais próximo é o **CHRONOS**: sem ele o resultado piora em 4 de 6 casos, mas o menor p ajustado é 0,186. ATLAS e FLOW não alteram nenhuma decisão.

### 6. Existe alguma estratégia com vantagem estatística real?

**Não.** Nenhum dos casos testados mostra vantagem com significância:
- conselho local do frontend com a correção;
- backend em modo de regras;
- variantes sem cada agente.

O cruzamento EMA 12/26 isolado (a estratégia padrão do CHRONOS, com 100% do capital) não passou por teste de significância. Ainda assim, perdeu de 35% a 69% em 5 dos 6 casos e ganhou 10% em BTC na validação.

O teste final reservado, executado uma única vez, também ficou negativo: −181,90 USDT em BTC e −117,80 USDT em ETH no frontend; −358,60 e −191,87 no backend.

### 7. Qual foi o maior prejuízo acumulado?

- **Maior drawdown:** 5,06% do patrimônio no frontend (ETH, 2022–2024) e 7,17% no backend (ETH, 2022–2024).
- **Pior período inteiro:** frontend −361,60 USDT (BTC, validação); backend −624,52 USDT (ETH, desenvolvimento).
- **Maior sequência:** 10 perdas seguidas, −174,91 USDT.
- **Maior perda individual:** −23,15 USDT (−2,25%, o stop mais os custos).

As perdas ficaram contidas porque o tamanho das posições (10% do patrimônio no frontend, 5% do caixa no backend) e o stop funcionaram.

### 8. Qual é o grau de confiabilidade estatística?

**Médio para as conclusões negativas, baixo para qualquer conclusão positiva.**
- **Amostra:** 75 a 410 operações e 365 a 912 dias por caso.
- **Método:** bootstrap em blocos de 7 dias e correção de Holm.
- **Separação:** dados reservados para o teste final e nenhum parâmetro ajustado.
- **O que fica comprovado:** que os custos importam e que não há vantagem demonstrada.
- **O que a amostra não permite:** detectar uma vantagem pequena, de menos de ≈ 0,3% por operação.
- **Limitações:** só BTC e ETH; FLOW sem histórico; nenhuma IA avaliada.

### 9. O que deve ser corrigido primeiro?

1. **Defeito do CAPITAL/`decide()`:** passar o valor permitido como número, ou arredondá-lo para baixo. É uma mudança no frontend; precisa de PR revisado por você, porque é código do Lovable.
2. **SENTINEL:** contar lacunas só nos candles recentes e nunca impedir um encerramento (encerrar reduz risco).
3. **Não fazer a "mais operações"** enquanto não houver vantagem: cada operação custa ≈ 0,30%. Antes de qualquer nova estratégia, registrar a hipótese no Learning Center e testá-la com o mesmo protocolo.
4. **Remover a objeção fixa dos agentes pendentes**, ou só contá-la quando a fonte existir.
5. Só depois disso, se você autorizar um orçamento, medir a contribuição da IA com chamadas reais (item 10).

### 10. Quais informações ainda estão ausentes?

- **O histórico real do modo local**, que fica no navegador. Sem ele não sei quais operações você viu dar prejuízo. Você pode exportá-lo ou mostrar a tela de operações.
- **Respostas reais de IA.** Sem elas, a comparação "matemática × matemática + IA" não pode ser feita. Exige orçamento autorizado.
- **Livro de ofertas histórico**, para avaliar o FLOW. Não há fonte pública gratuita.
- **Notícias, sentimento, on-chain e macro históricos**, para avaliar ORACLE, PULSE, LEVIATHAN e MACRO.
- **Custos reais de infraestrutura**, quando o backend estiver publicado.

## O que foi entregue

- **Coleta e replay:** `research/fetch-binance.mjs`, `research/engine.ts`, `research/run.ts`, `research/stats.ts` e, no backend, `research/replay_backend.py` e `research/analyze_backend.py`.
- **Resultados:**
  - frontend: `research/results/{desenvolvimento,validacao,teste_final}.json`;
  - backend: `research/results/backend_*.json`.
- **QUANT RESEARCH LAB:** `research/lab/`, com:
  - 8 pesquisadores (SHERLOCK, DARWIN, ARGUS, TEMPEST, REGIME, VALIDATOR, COST, JUDGE), sem permissão de ordem, de limite de risco ou de promoção;
  - QUANT LEARNING CENTER (`experimentos.jsonl`, somente acréscimo): 84 experimentos registrados, sendo 22 rejeitados, 56 inconclusivos e 6 com evidência favorável (todos sobre o efeito dos custos).
- **Testes:**
  - `src/lib/agents/capital-rounding.audit.test.ts` (reproduz o defeito);
  - `src/lib/research-lab.audit.test.ts` (8 testes: sem permissão de ordem, histórico imutável, sem promoção automática, DARWIN/VALIDATOR/JUDGE não afirmam sem significância).

Nada foi promovido para o sistema operacional. Os limites de risco não foram tocados.
