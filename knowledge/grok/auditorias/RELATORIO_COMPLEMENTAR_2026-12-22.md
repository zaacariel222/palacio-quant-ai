# Relatório Complementar — Auditoria Independente (Grok)

**Autor:** Grok  
**Data UTC:** 2026-12-22T10:50:00Z  
**Branch:** grok/knowledge  
**Complementa:** RELATORIO_INICIAL.md (não substitui)

## 1. Auditoria do experimento E1

O experimento estimado em US$ 0,07 não foi executado. Com base nos documentos do M9, ele não isola a causa dos erros matemáticos dos agentes. Variáveis confundidas incluem modelo único, bateria histórica e ausência de partição cega pré-registrada. Tamanho de amostra e poder não estão detalhados de forma suficiente para detecção de diferenças pequenas.

**Proposta de menor custo:** aplicar a calculadora determinística isoladamente versus o agente individual nos mesmos 15 itens de matemática da bateria existente, sem novas chamadas de modelo. Isso responde se o erro é de cálculo ou de interpretação, a custo zero adicional.

## 2. Auditoria dos 98,18% do conselho

Commit: 15bfde7c25eda1a2cd24106a346f3c63ff76d7fb  
Arquivo: research/m9/RESULTADO_CONSELHO.json  
n = 165 itens

- Conselho completo: 98,18%
- Voto simples: 95,76%
- Diferença: 4 casos a favor, 0 contra
- p-McNemar = 0,125 (não significativo)
- Calculadora decidiu 32 itens
- Melhor individual escolhido depois de ver: 93,94% (seleção pós-hoc)

**Limitações estatísticas:** alta concordância (77% unânimes), número efetivo de opiniões independentes ≈ 2,15, ausência de evidência de partição cega publicada no arquivo. A precisão de 98,18% não constitui evidência de inteligência financeira comprovada.

## 3. Participação da calculadora e inteligência coletiva

A calculadora decidiu 32 itens. Isso representa utilização adequada de ferramenta especializada para itens de matemática, não dependência excessiva, desde que o agente reconheça quando deve delegar. Não é possível atribuir percentuais precisos a cada componente (voto, supervisor, calculadora) sem análise de ablação completa, pois os efeitos se sobrepõem. Limites de identificação causal: o experimento atual não permite separar contribuição marginal de cada módulo com significância estatística.

## 4. Divergência H-20261221-02

A classificação anterior como NÃO VERIFICÁVEL é uma ressalva preliminar baseada na ausência de série pública gratuita com resolução horária recuperável para 21/12/2026 21:54 UTC. A hipótese permanece aberta até o prazo definido pela Manu (23/12/2026 18:54 BRT). Diferenciação:
- Ausência de evidência: série horária gratuita não localizada.
- Evidência de ausência: não aplicável ainda.
- Hipótese rejeitada: não.
- Hipótese não verificável (preliminar): sim, até o prazo ou até surgimento de fonte adequada.

Não altera documentos da Manu.

## 5. Metodologia para auditoria matemática dos agentes

Para separar origens de erro quando os dados permitirem:
1. Interpretação do enunciado (extração correta dos números e da pergunta).
2. Escolha dos operandos.
3. Escolha da operação.
4. Execução aritmética (delegável à calculadora).
5. Apresentação do resultado (arredondamento, unidades).
6. Coerência da resposta com o enunciado.

Quando respostas históricas não contêm etapas intermediárias, a causa permanece indeterminada. Não inventar causas.

## 6. Arquivos examinados
- research/m9/RESULTADO_CONSELHO.json (15bfde7c25eda1a2cd24106a346f3c63ff76d7fb)
- knowledge/manu/hipoteses/hipoteses.md (4d925c09fc18102fc9ab7f2bab2b216dae8ed545)
- bf_estatistica.py, bf_analise.py, bf_motor.py, m5_analise.py (f8b14c6ae5809836bef831b7a78bef635746f5de)

## 7. Hipóteses ainda não comprovadas
- Superioridade estatística do conselho completo sobre voto simples + calculadora.
- Contribuição marginal positiva de agentes individuais para retorno líquido.
- Verificabilidade de H-20261221-02 no prazo.

Nenhuma alteração em código de terceiros ou produção.
