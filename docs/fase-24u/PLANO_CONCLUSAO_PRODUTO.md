# Plano de conclusão do produto (19/12/2026)

**Produto a concluir: a plataforma de simulação.** Sem dinheiro real e sem promessa de rendimento.

Legenda: ✔ sim · ◐ parcial · ✘ não · NV não verificado nesta sessão. "Produção" se apoia nos registros anteriores; hoje só confirmei, em leitura, que os 15 contêineres estão no ar.

## 1. Matriz
| Componente | Implementado | Testado | Integrado | Validado isolado | Em produção | Pendência | Autorização |
|---|---|---|---|---|---|---|---|
| Trabalhador, 24 agentes, simulação, risco oficial | ✔ | ✔ | ✔ | ✔ | ✔ (versão antiga) | terminar o teste oficial | publicar correções |
| Banco, fila, API, frontend, proxy | ✔ | ✔ | ◐ | ✔ | ✔ | conferir telas × API (NV) | — |
| Domínio | ✔ | ◐ | ✔ | — | ✔ (15/12) | — | mudar DNS |
| Telegram e supervisão com alertas | ✔ | ✔ | ✔ | ✔ | ✔ | — | — |
| Backup e teste de restauração | ✔ | ✔ | ✔ | ◐ | ✔ | acompanhar o teste semanal; cópia externa | — |
| Correções 24-J (portão, objeções, custos, reparo) | ✔ | ✔ | ✘ | ✔ | ✘ | publicar após o teste | **sim** |
| Sombra do núcleo (24-K, até 17/01) | ✔ | ✔ | — | ✔ | ✔ em paralelo | observar | — |
| Sombra V3 (a partir de 04/01) | ✔ | ✔ | — | ◐ | ✔ em paralelo | observar | — |
| Sombra B, só descritiva (a partir de 11/01) | ✔ | ✔ | — | — | ✔ em paralelo | observar; segue reprovada | — |
| Calculadora, instruções v2, revisor, conselho, fluxo (24-U) | ✔ | ✔ sem IA | ✘ | ◐ | ✘ | experimento A–F | **orçamento** |
| Memória de experiências e institucional | ✔ | ✔ sem IA | ✘ | ✘ (aprendizado não provado) | ✘ | idem | **orçamento** |
| Estratégia aprovada | ✘ | — | — | ✘ | ✘ | só dado futuro | — |
| Dinheiro real | ✘ | — | — | — | ✘ | proibido | — |

## 2. O que impede
**Operação autônoma:** VPS **vence em 14/01/2027** sem renovação (último registro); correções de recuperação não publicadas; a avaliação paga depende de você digitar chave e consumo.

**Validação financeira:** nenhuma estratégia aprovada; o histórico já foi examinado; teste oficial até pelo menos 15/01; confirmação prospectiva de no mínimo 180 dias (não antes de cerca de julho/2027).

**Segurança pendente do dono:** revogar a chave antiga que ficou no histórico do servidor.

## 3. Caminho mais curto
| # | Passo | Quem | Quando |
|---|---|---|---|
| 1 | Renovar a VPS | **você** | antes de 14/01 |
| 2 | Revogar a chave antiga | **você** | já |
| 3 | Conferir telas × API, só leitura, e listar diferenças | eu | já |
| 4 | Pacote final: manual de operação, cópia externa, PRs para revisão | eu prepara, você cria os PRs | antes de 15/01 |
| 5 | Encerrar o teste oficial e publicar as correções com retorno pronto | eu, **com sua autorização** | a partir de 15/01 |
| 6 | Declarar a plataforma de simulação **concluída** | você | após o 5 |

**Fora do caminho (opcional, não atrasa a entrega):** experimento A–F, segundo modelo, integração da 24-U ao trabalhador e validação financeira. A validação financeira é acompanhamento contínuo, não fase do produto.

**Não abrir novas fases.** A 24-U se encerra com o experimento A–F: se não houver ganho demonstrado, os módulos ficam no laboratório.
