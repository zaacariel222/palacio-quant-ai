# Protocolo independente de pesquisa de rentabilidade (futuro)

Implementado como código verificável: `src/palacio/homologacao/protocolo.py` (`Preregistro`, `validar`, `GuardaReserva`) com 21 testes. Este documento é a parte humana.
**Não inicia pesquisa, não otimiza, não altera estratégia oficial, não toca os dados reservados.**

## 1. Dados reservados
- **Reserva:** tudo a partir de **16/12/2026 00:00 UTC** (teste oficial de 30 dias) e qualquer dado futuro. Nenhuma pesquisa lê esses dados antes da avaliação oficial (≥ 15/01/2027) e da autorização do fundador.
- `GuardaReserva` recusa (e registra a tentativa) qualquer leitura que alcance a reserva. O dado reservado é aberto **uma única vez**, com hipótese e critérios já gravados.

## 2. Pré-registro (obrigatório, antes de rodar qualquer coisa)
Campos: hipótese falsificável; `dados_ate`; **uma** métrica primária; critérios de aprovação **e** de reprovação; baselines (caixa, comprar e manter, SMA100); custos ≥ 0,15 % por lado **e** cenário de estresse maior; nº de variantes (≤ 12); correção para múltiplos testes (Holm/Bonferroni); α ≤ 0,05; mínimo de 100 operações; autor ≠ revisor independente; compromisso de publicar resultado negativo; limitações conhecidas. `validar()` rejeita o que faltar.

## 3. Regras estatísticas
Bootstrap por blocos para intervalos; retorno **composto e líquido**; anualização pela frequência observada; teste de causalidade (defasagem por timestamp); alinhamento por (timestamp, ativo) sem truncar; comparação sempre contra o caixa; Holm sobre **todas** as variantes testadas (inclusive as descartadas). Tamanho efetivo da amostra considera correlação entre ativos.
**Mínimo de 100 operações:** com ≈ 20 operações por 30 dias, janelas curtas **não** concluem sobre rentabilidade.

## 4. Anti-vício
Sem otimização ilimitada (orçamento fixo de variantes); sem escolher período, ativo ou métrica depois; sem remover resultado desfavorável; sem reutilizar o mesmo período como "novo". Dados exploratórios já vistos nunca contam como validação.

## 5. Independência
Quem escreve não é quem reexecuta (Grok reexecuta com o código congelado em commit). Relatório inclui hashes do código, dos dados e do pré-registro.

## 6. Resultado e governança
Template: hipótese, desvios do plano, resultado primário com IC, baselines, custos e estresse, limitações, decisão. **Resultado negativo é publicado com o mesmo destaque.** Aprovação estatística **não promove** estratégia automaticamente: a promoção é decisão do fundador, depois do teste oficial e de nova revisão de risco.

## 7. IA
Pesquisas com IA exigem cota paga prévia autorizada e dados sem vazamento (notícias históricas com data de publicação verificável). Sem isso, a hipótese é registrada como **NÃO TESTÁVEL**.
