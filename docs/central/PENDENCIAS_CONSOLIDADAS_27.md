# 27 pendências da Manu (`49d17a7`, 22/12/2026 ~09:05 BRT) — situação após os commits posteriores do Claude

Fonte: `knowledge/manu/PENDENCIAS_CONSOLIDADAS.json` @ `49d17a7`. A Manu transferiu o monitoramento ao Claude e pausou as rotinas dela. "Superada" = existe commit posterior com evidência; **proposta** de encerramento, que só vale após conferência independente. Nada é fechado por declaração.

| ID | Resp. | Gravidade | Situação da Manu | Situação consolidada agora | Evidência |
|---|---|---|---|---|---|
| CLD-001 | Claude | ALTA | encerrada | encerrada (+5 lacunas da revisão corrigidas) | `19d1473`, `396087f`, testes de gatilho |
| CLD-002 | Claude | MÉDIA | aberta | **superada (proposta)** | `a9df339` ESTADO/leitura regenerados; prova separada de declaração |
| CLD-003 | Claude | MÉDIA | aberta | **superada (proposta)** | `a9df339`; INTEGRACOES_E_LIMITES corrigido |
| CLD-004, 005, 007, 008, 009 | Claude | var. | encerradas | encerradas | sem objeção |
| CLD-006 | Fundador | MÉDIA | limitação estrutural | limitação estrutural | cron só na `main`; não mergeio |
| CLD-010 | Claude | ALTA | aberta | **superada (proposta)**: preço verificado, sem divergência; premissa de tokens da ferramenta divergente | `b6dbebb`, `E1_PRECO_VERIFICADO.md`; NAO_VERIFICADO: endpoint Models |
| CLD-011 | Claude | MÉDIA | aberta | **superada (proposta)**: dry-run publicado, 38 testes; executor pago NÃO existe | `b6dbebb` |
| CLD-012 | Claude | MÉDIA | aberta | aberta (fundador: valor efetivamente pago, câmbio) | — |
| GRK-001 | Grok | CRÍTICA | encerrada | encerrada | — |
| GRK-009 | Grok | ALTA | aberta | **superada por decisão do gestor**: script defeituoso preservado como histórico; referência = implementação do Claude | `9a38791` |
| GRK-010 | Grok | MÉDIA | aberta | **superada (proposta)**: reprodução independente 429/429 com 76 ZIPs verificados; sem o CSV original do gestor | `9a38791` |
| GPT-001 | ChatGPT | MÉDIA | aberta | **superada (proposta)** quanto aos 76 ZIPs + checksum oficial; o CSV do gestor segue não conferido | `9a38791` `mv_manifesto_zips.json` |
| GRK-002…007 | Grok | var. | abertas | abertas (NÃO VERIFICADO se `90a3ea5` as corrigiu; conferir antes de fechar) | — |
| GRK-008 | Grok | INFO | limitação | limitação estrutural | — |
| MNU-001 | Manu | BAIXA | encerrada | encerrada | — |
| MNU-002 | Manu | MÉDIA | aberta | aberta (segunda fonte de reservas) | — |
| MNU-003 | Manu | BAIXA | em andamento | em andamento; consolidar após 23/12 07:43 BRT | — |
| MNU-004 | Manu | BAIXA | aberta | aberta (fundador) | — |

Contagem: das 19 não encerradas, **7 propostas de superação** (CLD-002, 003, 010, 011, GRK-009, GRK-010, GPT-001) → restam 12 abertas/limitações, das quais 4 dependem do fundador (CLD-006, 012, MNU-004, decisões de privacidade). Pendência nova do Claude: CI vermelho na integração por guarda do conjunto reservado (E1) — ver relatório.
