# Fase 24-W — relatório executivo (19/12/2026)

Tudo experimental. Produção, sombra V3, teste oficial, experimento A/E e holdout não foram tocados. Nenhuma chamada de IA paga pelo produto. Nenhum dado a partir de 16/12/2026. Todo o histórico usado já tinha sido examinado: **nada aqui prova rentabilidade**.

## Veredito (auditoria por subagente separado)

| Item | Veredito |
|---|---|
| NEURAL V2 | aprovado com ressalvas |
| TREND V2 | **reprovado**, não usar |
| VOLUME V2 | aprovado com ressalvas, **só em velas diárias** |
| Memória de erros | reprovada na auditoria; defeitos corrigidos depois, **sem segunda auditoria** |
| Centro de treinamento | aprovado com ressalvas; teste de causalidade corrigido depois |

Nenhuma versão está ligada a produção, ao trabalhador ou a qualquer agente.

## Antes e depois

| Agente | Medida | V1 | V2 |
|---|---|---|---|
| NEURAL | falsa vantagem em séries sem previsibilidade | 42,7% | 0,68% (IC95 0,46–0,98%); auditor, 12 famílias novas: 0,50% |
| NEURAL | detecta vantagem plantada (φ=0,2, 1000 retornos) | 91,8% | 86,7% |
| TREND | líquido 1 h, 03/2025–12/2026, BTC / ETH | −64,3% / −63,6% | −45,8% / −48,2% (comprar e manter: −44,2% / −34,8%) |
| VOLUME | pico seguido de colapso (simulado por nós) | 0/128 | 128/128 |
| VOLUME | alerta em movimento legítimo | 28,5% (alerta antigo) | `padrao_suspeito` 1/158 (IC sup. 3,5%) |

## Ressalvas que mudam a leitura

**NEURAL** (`RELATORIO_NEURAL.md`)
* A primeira estatística reprovou na detecção (66%); foi trocada depois de ver o resultado. Critérios e nível não mudaram.
* **Com as 300 velas que a produção entrega, a detecção de φ=0,2 cai para 26%** e abaixo de cerca de 202 ele sempre se abstém. Antes de integrar, precisaria de janela maior.
* Vantagem que já acabou ainda é declarada em 47% dos casos; pode declarar vantagem que os custos anulam; inversão de deriva engana em até 42%.

**TREND** (`RELATORIO_TREND.md`)
* Os critérios de cenário "passam" porque o filtro usa a mesma medida que rotula o cenário. Não é evidência.
* Perde menos que o V1 só por operar menos; um filtro aleatório equivalente faz melhor na maioria das rodadas.
* **As 349 saídas** (−975,76 USDT; 347 analisadas, lista gravada, não reproduzida): 178 antecederam preço menor em 24 h e 169 não; nada conhecido no instante separa os grupos (AUC 0,47–0,52). Coerente com a 24-L: o problema é entrada sem vantagem mais custo, não a saída.

**VOLUME** (`RELATORIO_VOLUME.md`)
* A manipulação é simulada e desenhada por nós. O sinal indica anomalia, nunca manipulação comprovada.
* O critério de pico injetado depende de uma definição criada depois do protocolo; o de liquidez natural usa a mesma regra no rótulo e no detector.
* Em velas de 1 h, o intervalo da produção, `padrao_suspeito` e `divergencia` não disparam. Não serve à produção atual.

## Memória de erros dos 24 agentes
`coletivo/memoria_erros.py` usa a memória só de acréscimo já existente. Cada registro exige agente, versão, contexto, evidências datadas antes da decisão, resultado observado depois, causa provável, lição, teste, risco de regressão e reversão. Lição nasce hipótese; reverter é invalidar.

Corrigido após a auditoria: lição nova herdava validação antiga (agora só chega à decisão com validação posterior a ela); registro podia ficar pela metade; evidência futura em outro fuso era aceita. A correção ficou em `diario.py`, porque `memoria.py` faz parte do experimento A/E congelado. Limite: `Memoria.promover` sozinho ainda aceita a marca "validado" com validação antiga; a lição não chega à decisão.

Não há lições validadas. É uma estrutura, **não aprendizado demonstrado**.

## Impacto nos outros 21 agentes
Nenhum. Os módulos V2 são arquivos novos que nenhum agente importa. A memória de erros passa a aceitar registros de qualquer um dos 24, sem mudar decisões. A correção em `diario.py` vale para todos e só torna a entrada de lições mais restrita. Não foi feita medição de desempenho dos 21 nesta fase.

## O que falta para concluir o produto (plataforma de simulação)

| # | Passo | Quem | Quando |
|---|---|---|---|
| 1 | **Renovar a VPS** (vence 14/01, sem renovação, ~10 h antes do fim do teste oficial) | fundador | antes de 14/01 |
| 2 | Revogar a chave antiga | fundador | já |
| 3 | Conferir telas × API, só leitura | engenharia | já |
| 4 | Manual de operação, cópia externa dos backups, PRs para revisão | engenharia + fundador | antes de 15/01 |
| 5 | Encerrar o teste oficial e publicar as correções 24-J com retorno pronto | engenharia, **com autorização** | a partir de 15/01 |
| 6 | Declarar a plataforma concluída | fundador | após o 5 |

Fora do caminho: experimento A/E (autorizado, aguardando execução), qualquer V2 desta fase e validação financeira. **Não há estratégia aprovada.**

Recomendação: não investir mais no TREND; o NEURAL V2 só vale revisitar se a produção puder fornecer janela maior; não abrir novas fases.

## Reprodução
`research/fase24/excelencia_24w/`: `PROTOCOLO_24W.md` (commit `d447d1b`, anterior às versões), `avaliar_{neural,trend,volume}.py`, `auditar.py`, resultados em JSON e `AUDITORIA.md`. Testes em `tests/test_fase24w_*.py`. Os CSVs de preços não estão no repositório.
