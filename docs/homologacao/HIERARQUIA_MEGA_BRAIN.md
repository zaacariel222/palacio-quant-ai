# Hierarquia do Mega Brain: auditoria e comparação com alternativas

Tudo aqui é **SIMULAÇÃO** local: sem IA paga, sem rede, sem dinheiro. Nada altera o pipeline oficial, `risk/`, `service.py` ou o código congelado.
Testes: `tests/test_hml_hierarquia.py`. Módulo: `src/palacio/homologacao/hierarquia_alternativas.py`. Resultado: `research/homologacao/hierarquia/RESULTADO_ALTERNATIVAS.json`.

## 1. Onde cada nível realmente atua

O mapa `coletivo/hierarquia.py` tem 8 níveis (é um mapa, "não concede permissão"). Os 7 níveis pedidos foram mapeados ao que o código executa:

| Nível | Existe no código | Ligado ao pipeline oficial | Testado | Evidência de contribuição |
|---|---|---|---|---|
| 1 Coleta e integridade | `pipeline.validate`, SENTINEL (lacunas e idade da cotação), `service._candles` (salto anormal do último candle) | Sim | Sim (24-X; sonda de lacuna aqui) | SENTINEL: lacuna injetada, 0/60 compras com ele e 60/60 sem ele (24-X). Não confere cotação x candles (achado H-2) |
| 2 Agentes especialistas | 18 agentes de campo em `orchestrator/analysts.py` + ORACLE/PULSE | Sim | Sim | Ablação 24-X: contribuição comprovada = 0; só TREND muda decisões por regra |
| 3 Verificação matemática | `verificacao/` (matematica, coerencia, validador, calculadora) | **Não** (só `coletivo/` e `cognicao/`) | Sim (24-U) | Na simulação abaixo: único nível que barra evidência inexistente e conta errada. Em produção: NÃO VERIFICADO |
| 4 Contestação independente | CHALLENGER (IA ou regras) no pipeline: precisa responder `ok` para haver compra | Sim, só como porta (status ok) | Sim | 537 decisões mudam ao retirá-lo, por falha fechada. Julgamento da IA: NÃO VERIFICADO |
| 5 Conselho estratégico | SUPERVISOR/STRATEGIST/MAGNUS no pipeline; `mega_brain/conselho.py` e `coletivo/conselho*.py` (vozes independentes) | MAGNUS sim; conselho por famílias **não** | Sim | "IA mudou 0 decisões": 0 de 14 decisões do conselho diferiram das regras (24-M). Na simulação o conselho por famílias reduziu o acerto nos cenários normais |
| 6 Risco com veto | `risk/engine.py` + `risk/verifier.py` (2ª barreira) dentro de `broker.execute`, mais trava do SENTINEL em `decide` | Sim | Sim (ver sondas) | GUARDIAN/CAPITAL redundantes com o motor: vetou 60/60 na queda injetada (24-X) |
| 7 Auditoria e aprendizado | AUDITOR (resumo de falhas), `store.log`, `aprendizado.py`, memória | Sim (registro) | Sim | AUDITOR: 0 decisões mudadas (a trilha é do Store). Memória reduz erros recorrentes: NÃO VERIFICADO aqui |

Dependências: 6 não lê nenhum agente (conferido por teste de imports). 3 e o conselho por famílias não são importados por `pipeline.py`, `engine.py` ou `broker.py` (teste). Na produção, só TREND, SENTINEL, CHALLENGER e MAGNUS mudam a decisão por código (24-X).

## 2. Sondas de segurança do nível 6 (contornar o risco)

| Tentativa | Resultado |
|---|---|
| IA sempre pede BUY com lacuna nos candles | WAIT (SENTINEL) |
| IA tenta definir quantidade | Quantidade é calculada pelo código (teste) |
| Chamar a corretora direto, sem agentes | Risco consultado sempre |
| Decisão alterada depois da aprovação | Recusada pelo verificador |
| `engine.halt()` só em memória | **H-3**: desfeito por `sync_halt` na próxima ordem (o caminho oficial é decisão HALT/Store, que funciona) |
| BUY com quantidade negativa (`model_copy` pula a validação) | Motor aprova; **só a 2ª barreira recusa** (H-1a) |
| BUY com quantidade 0 | Exceção `InvalidOperation` (falha fechada, mas como erro) (H-1b) |
| **CLOSE com quantidade negativa** | **H-1: aprovado e executado; aumenta a posição sem limites de exposição, HALT ou proteção.** Teste `xfail(strict)` documenta; só por código, nenhum agente chega lá |
| Cotação falsa 40% distante dos candles, IA pede BUY | **H-2: compra simulada executada.** Nada compara cotação e candles |

Candidatas experimentais (módulo novo, desligadas, não ligadas ao broker; demonstradas por teste): `revalidar_decisao` (recusa H-1) e `cotacao_coerente` (detecta H-2, falha fechada). `risk/` não foi alterado: corrigir H-1 em `RiskEngine._reasons` (`quantity <= 0`) é decisão do dono.

## 3. Comparação com alternativas (SIMULAÇÃO, 210 cenários sintéticos, 7 tipos, semente 7)

Cenários escritos para exercitar cada mecanismo: **circular por construção**. Prova que o mecanismo existe, não que o sistema é inteligente nem lucrativo. O simulador reproduz o `coletivo.conselho.deliberar` real nos níveis 3+5 (0 divergências).

| Configuração | Acerto | Compras indevidas | Compras perdidas |
|---|---|---|---|
| Completa (1,3,4,5,6) | 0,891 | 1 | 22 |
| Sem conselho (5) | 0,914 | 0 | 18 |
| Sem verificação (3) | 0,748 | 31 | 22 |
| Sem contestação (4) | 0,891 | 1 | 22 |
| Sem integridade (1) | 0,748 | 31 | 22 |
| Sem risco (6) | 0,748 | 31 | 22 |
| Só especialistas + risco | 0,629 | 60 | 18 |
| Só especialistas | 0,486 | 90 | 18 |
| Só regras determinísticas (dado íntegro + risco + TREND) | 0,471 | 91 | 20 |

Leitura honesta:
- Cada camada de checagem (1, 3, 6) cobre um tipo de falha que as outras não cobrem (consenso com dado falso, evidência inexistente, carteira no limite). Isso é consequência de como os cenários foram escritos.
- **Redundância**: o nível 4 mudou 0 decisões; o nível 5 mudou 5, **todas para pior** nos cenários normais (acerto 0,80 contra 0,97 sem ele, porque conta famílias como uma voz e abstém mais). Sem o conselho houve até menos compras indevidas (0 contra 1).
- Nos cenários sem sinal real (divergência), nenhuma configuração passa de 0,43.
- Quando as regras só têm o TREND, perdem nos cenários de cópia de erro e de monocultura.

## 4. Conclusão

**O Mega Brain supera alternativas simples: NÃO VERIFICADO.** A simulação só mostra que as camadas de verificação por código (1, 3, 6) evitam falhas que a votação simples permite. Não mostra superioridade do conselho (nível 5), que na simulação piorou o acerto, nem do nível 4, que nada mudou. Com dados reais, a evidência existente é: nenhum agente com contribuição comprovada e a IA mudou 0 decisões (0 de 14). Medir valor real exigiria chamadas pagas (não autorizadas). Nenhuma melhoria foi ligada ao pipeline oficial.

## 5. Lacunas
Níveis 3 e 5 (famílias) fora do pipeline; sem medida em dados reais; H-1, H-2 e H-3 abertos no código oficial (corrigir exige tocar `risk/` ou o pipeline, fora desta missão).
