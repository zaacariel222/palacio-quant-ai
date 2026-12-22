# E1 fatorial: tarifa e identificador verificados em documentacao oficial (PEND-CLD-010)

Consulta em 2026-12-22 (aprox. 08:55 -03:00), pelas ferramentas de documentacao oficial da Anthropic (plugin claude-platform docs). Nenhuma chamada paga, nenhuma chave.
Dados estruturados: `research/homologacao/e1_fatorial/e1f_preco_verificado.json` (status VERIFICADO / NAO_VERIFICADO por campo, com URL, data e trecho).

## Fontes
- https://platform.claude.com/docs/en/about-claude/pricing
- https://platform.claude.com/docs/en/models/haiku-5-5/overview

## Resultado
| Campo | Valor | Status | Trecho curto da fonte |
|---|---|---|---|
| Existencia / estado | ativo (lancado 2026-10-07; retirada nao antes de 2027-10-07) | VERIFICADO | "Active (latest)" |
| Identificador (API) | `claude-haiku-5-5` | VERIFICADO | "Model ID: claude-haiku-5-5" |
| Entrada, prompts ate 100 mil tokens | US$ 0,10 / MTok | VERIFICADO | "Claude Haiku 5.5 (for prompts up to 100,000 tokens)" |
| Saida, ate 100 mil | US$ 0,50 / MTok | VERIFICADO | idem |
| Entrada / saida, acima de 100 mil | US$ 0,50 / US$ 2,50 | VERIFICADO | "for prompts over 100,000 tokens" |
| Cache escrita 5m / 1h; leitura | 0,125 / 0,20; 0,01 | VERIFICADO | (nao usados no E1) |
| Batch | 50% de desconto | VERIFICADO | "50% discount on input and output" (E1 usa chamadas sincronas) |
| Sobrecarga de sistema com ferramenta | 286 (auto) / 406 (any) tokens por chamada | VERIFICADO | tabela "Tool use system prompt tokens" |
| Tokenizador | ~30% mais tokens que o Haiku 4.5 | VERIFICADO | "approximately 30 percent more tokens" |
| Thinking | adaptativo, ligado por padrao | VERIFICADO | "Adaptive thinking is on by default" |
| Existencia pelo endpoint Models da API | - | NAO_VERIFICADO | exige chamada autenticada (proibida) |
| Tarifa realmente faturada / desconto da conta | - | NAO_VERIFICADO | so com o `usage` e o Console apos autorizacao |

## Comparacao com `config/models.yaml` e o protocolo
- `prices.claude-haiku-5-5: [0.1, 0.5]` e a tarifa do protocolo CONFEREM com a documentacao (prompts ate 100 mil tokens; os itens do E1 ficam em poucas centenas de tokens). **Nao ha divergencia de tarifa.**
- A hipotese de PEND-CLD-010 (US$ 1,00 / US$ 5,00) e a tarifa do **Haiku 4.5** na mesma tabela, nao do `claude-haiku-5-5`. O piloto NAO custa 10x mais por esse motivo.
- Divergencia de PREMISSA (nao de tarifa): o protocolo assume 120 tokens de entrada para a ferramenta e ignora a sobrecarga documentada de 286/406 tokens por chamada com `tools`; ate 3 chamadas por item em braco com ferramenta. O dry-run corrige isso (ver `E1_DRYRUN.md`): o custo maximo conservador fica ~1,9x a 2,1x o "custo_max" do protocolo. O protocolo congelado e o yaml NAO foram alterados.
- Risco nao fechado: com thinking adaptativo ligado por padrao, tokens de raciocinio sao cobrados como saida. O transporte da 24-T desliga o thinking (`thinking: disabled`, `effort: low`); o executor do E1 deve fazer o mesmo. O teto `max_tokens` limita o pior caso, ja contado no custo maximo.
