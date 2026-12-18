# Causas dos resultados financeiros negativos — Fase 24-P (Missão 6)

Resultado a explicar (laboratório corrigido da 24-M, **exploratório**, 01/03/2025–15/12/2026, BTC e ETH, 1 h, US$ 10.000 simulados, custo 0,15 % por lado):
núcleo (A=B) **−7,44 %**; Mega Brain (D) **−3,70 %**; SMA100 (mesmo tamanho) **−12,62 %**; comprar e manter 50/50 **−41,77 %**; caixa **0 %**. Competição: **TODAS REPROVADAS**.
Nada abaixo foi usado para ajustar estratégia; é diagnóstico. Cada causa vem com a evidência e com o que **não** está provado.

## 1. Problemas de engenharia
| Achado | Evidência | Explica o prejuízo histórico? |
|---|---|---|
| Laboratório antigo do Grok truncava séries, somava retornos, ignorava custos e causalidade → conclusão INCONCLUSIVA | corrigido e testado na 24-M (30 testes) | Afetava a **medição**, não a estratégia. Corrigido |
| SENTINEL de produção declara "dados íntegros" com dado ruim (falso-OK em 7 de 17 cenários); 11 outros agentes também | matriz da 24-P: `COMPETENCIA_AGENTES.md` | **Não há evidência**: o replay histórico usou candles íntegros. Mas pode causar perda em operação real (ciclo completo: a produção compra em 2 de 13 cenários de dado ruim; o ciclo blindado, em 0) |
| ORACLE falha 34,8 % por cota; `refresh` sem proteção no EXECUTOR | fichas 24-M; teste direto da 24-P | Não afeta o histórico (sem IA, sem notícias) |
**Conclusão:** engenharia não explica o resultado negativo histórico; explica riscos operacionais futuros.

## 2. Problemas de dados
- **Regime desfavorável:** o próprio mercado caiu (comprar e manter −41,77 %, queda máxima −69,74 %). Estratégia só-compra em mercado em queda perde ou fica fora.
- **Dois ativos muito correlacionados** (BTC e ETH): não são duas amostras independentes.
- **Sem notícias históricas:** o ORACLE só passou a ser alimentado em 15/12/2026. O valor de notícias/IA **não pode ser testado no passado** sem risco de vazamento; a versão com IA é **NÃO VERIFICADA**.
- Dados da comparação são **reconstruídos** por replay (modo regras), não decisões reais de produção.

## 3. Ausência de vantagem estatística
- A: IC95 da média por período **exclui zero (negativo)**; E (ambas): negativo. D: IC inclui zero. Nenhuma arquitetura bate o caixa.
- "C (Mega Brain) supera A" **não está provado**: p ajustado de Holm = 0,307.
- NEURAL "não supera a referência" (acerto no teste × maioria); modelos da Fase 06.2 rejeitados (Holm 1,0); PULSE sem poder preditivo (Holm 0,986).
- Ablação: tirar SENTINEL não altera nenhuma decisão (p Holm 1,0); tirar TREND zera operações (p 0,157, sem piora significativa); nenhum agente tem contribuição comprovada.

## 4. Impacto dos custos
- Custo do corretor simulado: 0,10 % taxa + 0,05 % derrapagem = **0,15 % por lado**.
- SMA100 (1.432 mudanças de posição): custos = **11,27 %** do patrimônio contra retorno líquido **−12,62 %** ⇒ retorno bruto ≈ **−1,35 %** (diferença aritmética, aproximada). Os custos explicam ≈ 90 % da perda dessa estratégia; sem custo ela quase empata com o caixa — **não** vence o caixa.
- D perde menos que B porque **opera menos** (261 × 429 operações), não por prever melhor. Decomposição bruto×custo de A e D: **NÃO VERIFICADA** (custos embutidos no patrimônio simulado).
- Custo fixo real do projeto ≈ R$ 121/mês (VPS R$ 108,99 + IA ≈ US$ 2,1). **Ilustração, não projeção:** com capital real de R$ 500, esse custo fixo equivaleria a ≈ 24 % ao mês — nenhuma estratégia testada chega perto de cobri-lo.

## 5. Limitações das amostras
- **Dados já examinados** em várias fases: p-valores deste período são otimistas (múltiplos olhares). Por isso é **exploratório**.
- B e D: 655 períodos diários efetivos e 429/261 operações em ≈ 21 meses ⇒ ≈ **20 operações em 30 dias**. O teste oficial de 30 dias **não alcança** o mínimo de 100 operações do protocolo (`PROTOCOLO_PESQUISA_RENTABILIDADE.md`): ele serve para validar **operação e risco**, não para concluir sobre rentabilidade.
- Um único regime (queda) e uma única janela.
- A (24 agentes originais) não foi reexecutada (≈ 2 h de CPU); evidência da 24-J: 0 decisões diferentes do núcleo em regras.

## 6. Limitações da inteligência artificial
- Nas respostas reais disponíveis, o conselho respondeu **WAIT em 100 %**; em 14 decisões comparadas, a IA não alterou nenhuma decisão das regras. Valor incremental da IA: **não demonstrado** (nem negativo, nem positivo).
- Só 3 chamadas reais do conselho em produção.
- O esquema `AgentReport` **não tem campo de confiança**: calibração não é mensurável sem reconstrução.
- Testar IA no passado exige chamadas pagas e notícias históricas sem vazamento: não feito. Sem isso, qualquer afirmação sobre IA e rentabilidade seria invenção.

## Síntese (sem promessa)
Perdas históricas = **mercado em queda + custos de operar + ausência de vantagem estatística demonstrada**, medidas com uma ferramenta corrigida. Engenharia e IA ainda não demonstraram que mudam isso. **Não há rentabilidade comprovada.** O que reduz perda de forma comprovável hoje é **operar menos** e **não operar sem dado íntegro**.
