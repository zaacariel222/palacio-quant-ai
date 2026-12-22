# E1 fatorial: dry-run completo (PEND-CLD-011)

Modulo: `research/homologacao/e1_fatorial/e1f_dryrun.py`. Testes: `tests/test_e1_dryrun.py` (20). Zero rede, zero chave, zero chamada paga.

## O que faz
1. Le `e1f_protocolo.json` e confere `e1f_protocolo.sha256` (recusa: `HashDivergente`, saida 2).
2. Exige `e1f_preco_verificado.json` com os campos obrigatorios VERIFICADOS, modelo igual ao do protocolo e tarifa igual a do protocolo E de `config/models.yaml` (ausente / NAO_VERIFICADO / divergente: `PrecoNaoVerificado`, saida 2).
3. Regenera os itens e confere os hashes congelados (`ItensDivergentes`).
4. Monta cada chamada (desenho, item, agente, braco, system, user, tools); ordem dos bracos embaralhada por semente fixa dentro de item x agente.
5. Prova isolamento stateless (`verificar_isolamento`): 1 mensagem por chamada, sem historico, ferramenta/instrucao/formato so onde o braco manda, ids unicos, nenhuma lista mutavel compartilhada.
6. Estima entrada localmente: `ceil(caracteres/3 * 1,25) + 64` + (com ferramenta) 406 tokens de sistema + esquema; saida = teto 700 tokens por chamada; ate 3 chamadas (1 + 2 rodadas) com contexto acumulado. Faixa > 100 mil tokens usaria a tarifa alta.
7. Compara o custo maximo com os tetos duros US$ 0,50/dia (com margem de US$ 0,10 e consumo informado da producao) e US$ 5/mes. Bloqueia se exceder; `exigir_liberado(relatorio)` levanta `TetoExcedido`.
8. Le os tetos da Guarda (`src/palacio/cognicao/pago_t.py`) so por AST (sem importar, sem alterar) e avisa quando o desenho excede a parcela diaria da avaliacao (US$ 0,10) ou o total (US$ 0,84).

## Comandos
```
python research/homologacao/e1_fatorial/e1f_dryrun.py --desenho PILOTO_A_B_C_F      # saida 0 se liberado, 2 se bloqueado
python research/homologacao/e1_fatorial/e1f_dryrun.py --json research/homologacao/e1_fatorial/e1f_dryrun_relatorio.json --md research/homologacao/e1_fatorial/e1f_dryrun_relatorio.md
python research/homologacao/e1_fatorial/e1f_dryrun.py --desenho PILOTO_A_B_C_F --producao-hoje 0.40   # bloqueia (0,40+0,10+custo > 0,50)
python -m pytest tests/test_e1_dryrun.py tests/test_e1_fatorial.py -p no:cacheprovider -W ignore
```
Relatorio deterministico (sem relogio): `e1f_dryrun_relatorio.json` / `.md`. O CLI leva ~1 min (gera os itens).

## Resultado (tarifa 0,10 / 0,50; producao informada = 0)
| Desenho | Bracos | Req. planejadas / chamadas API max | Custo max conservador | Protocolo max | Veredito |
|---|---|---|---|---|---|
| PILOTO_A_B_C_F (144 esperadas) | A,B,C,F x 24 itens x 1 agente | 96 / 192 | US$ 0,097 | 0,053 | liberavel p/ autorizacao |
| E1_original_A_vs_pacote | A,F x 51 x 3 | 306 / 612 | US$ 0,313 | 0,169 | liberavel nos tetos duros; AVISO: > parcela diaria da Guarda (0,10): >= 4 dias |
| PRINCIPAL_FATORIAL_2x2 | A,B,C,BC x 80 x 3 | 960 / 1920 | **US$ 0,971** | 0,521 | **BLOQUEADO** (> 0,50/dia); >= 3 dias (tetos duros) e > total da Guarda (0,84) |
| PRINCIPAL_COMPLETO_6_BRACOS | 6 bracos x 80 x 3 | 1440 / 3360 | **US$ 1,754** | 0,852 | **BLOQUEADO**; >= 5 dias; > total da Guarda (0,84) |

Se o executor dividir o orcamento de 700 tokens entre as rodadas de um item (como o protocolo supoe), o maximo cai (piloto 0,057; fatorial 0,568; completo 0,949), mas o fatorial 2x2 e o completo continuam acima do teto diario. Ainda assim a estimativa conservadora e a que vale para a decisao.

## Resultados negativos e limites
- O piloto cabe nos tetos duros; os desenhos principais NAO cabem num unico dia e excedem o teto total da avaliacao da Guarda (US$ 0,84) - exigem autorizacao nova do proprietario, divisao em dias e/ou revisao dos tetos (nao feita aqui).
- O custo maximo conservador e ~1,9x a 2,1x o do protocolo (sobrecarga de ferramenta de 286/406 tokens por chamada, nao contada no protocolo, e 3 chamadas por item com saida no teto). O custo ESPERADO nao foi remedido: nenhuma chamada real existe.
- A estimativa de tokens e local (caracteres/3 com margem 1,25): nao foi comparada com o contador oficial de tokens (exige API). A Guarda, ao executar, usa limite por byte, mais estrito.
- O consumo da producao (`--producao-hoje/--producao-mes`) e informado por quem executa; padrao 0.
- Para E1_original e desenhos principais, o protocolo fixa so a CONTAGEM de itens; o dry-run usa os primeiros n itens do conjunto principal (piloto: os 24 do piloto).
- O executor pago continua inexistente: este modulo e o portao (hash + preco + teto) que ele deve chamar antes de qualquer envio, alem da Guarda.
