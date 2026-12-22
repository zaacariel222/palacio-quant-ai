# E1 — reconciliação 96 × 144 × 192 chamadas e custo do E1 original (execução paga SUSPENSA)

Fontes: `E1_FATORIAL.md` §7–8, `e1f_dryrun.py`/`e1f_dryrun_relatorio.json` (commit `b6dbebb`), `e1f_preco_verificado.json`. Nada aqui executa chamada paga.

## Piloto A, B, C, F (24 itens × 1 agente MAGNUS) — três números, três definições
| Número | O que conta | Conta |
|---|---|---|
| **96** | pares item×braço = requisições INICIAIS (1 por item e braço) | 24 × 4 |
| **144** | chamadas ESPERADAS: braços sem ferramenta (A, C) = 1 chamada; braços com ferramenta (B, F) = 2 (pedido + devolução do resultado da calculadora) | 24 × (1+2+1+2) |
| **192** | chamadas MÁXIMAS na API: braços com ferramenta podem ter até 3 rodadas | 24 × (1+3+1+3) |

Não há contradição, mas o texto de `E1_FATORIAL.md` §7 escrevia "24 × 1 × 4 = 144", o que é aritmeticamente falso (24×4 = 96): a fórmula correta é a da tabela acima. O relatório do dry-run chama 96 de "planejadas" e 192 de "máx. na API"; 144 é a expectativa do protocolo. Correção textual feita nesta nota; o protocolo congelado e `config/models.yaml` NÃO foram editados.

## Custos (modelo `claude-haiku-5-5`, US$ 0,10 entrada / 0,50 saída por MTok, ≤100 mil tokens; fonte oficial consultada em 22/12/2026)
| Desenho | Chamadas planejadas / máx. na API | Custo máx. do protocolo | Custo máx. conservador (dry-run) | Veredito |
|---|---|---|---|---|
| Piloto A,B,C,F | 96 / 192 (esperadas 144) | US$ 0,053 | US$ 0,097 | cabe na fatia diária da avaliação (US$ 0,10) → liberável SOB AUTORIZAÇÃO |
| E1 original (A × pacote) | 306 / 612 | US$ 0,169 | US$ 0,313 | cabe nos tetos duros (US$ 0,50/dia; US$ 5/mês), mas **excede a fatia diária de US$ 0,10 da avaliação**: exige ≥ 4 dias pela Guarda |
| Fatorial 2×2 | 960 / 1920 | US$ 0,521 | US$ 0,971 | bloqueado (> US$ 0,50/dia) |
| Completo 6 braços | 1440 / 3360 | US$ 0,852 | US$ 1,754 | bloqueado |

**Sobre a segunda inconsistência:** "E1 original US$ 0,313" e "só o piloto liberável" referem-se a regras diferentes. 0,313 cabe no teto duro diário de US$ 0,50 (com a margem de US$ 0,10 reservada: 0,40) mas não na parcela diária da AVALIAÇÃO (US$ 0,10) que a Guarda aplica a esta frente; por isso o E1 original só seria executável diluído em ≥ 4 dias, enquanto o piloto (0,097 ≤ 0,10) cabe em 1 dia. O texto "somente o piloto seria liberável" deve ser lido como "somente o piloto cabe em um único dia da fatia de avaliação". Em qualquer caso a execução paga permanece SUSPENSA e inexistente (o dry-run é só o portão).

## Raciocínio (thinking)
O raciocínio adaptativo vem LIGADO por padrão no modelo e é cobrado como saída; o executor do E1 precisa desligá-lo ou fixar o teto de saída (700 tokens) — premissa já embutida no custo máximo. Se desligar é suportado pelo `claude-haiku-5-5` e o efeito experimental disso: **NÃO VERIFICADO** (exige consulta com chave/endpoint; zero chamadas pagas). Registrado como pré-condição do executor.
