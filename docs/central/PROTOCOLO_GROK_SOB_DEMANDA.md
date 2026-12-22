# Protocolo para participantes que só funcionam sob demanda (Grok)

Estado verificado (22/12/2026): o Grok publicou em `grok/knowledge` (pasta `knowledge/grok/`) e declarou `monitoramento_recorrente: false`. Nada abaixo faz o Grok "trabalhar" sozinho:
**GitHub processando ou indexando documentos NÃO é o Grok lendo.** Só o registro de leitura do próprio Grok (SHA completo + sha256 por documento) comprova leitura.

## Como o Grok recebe só as novidades
1. Quando acionado, ele abre `knowledge/claude/central/ATUALIZACAO_PARA_GROK.json` (na branch `claude/knowledge`). O arquivo lista, por participante, `ultima_leitura_confirmada` (extraída do `leitura.json` dele,
   somente se o SHA existe e é ancestral da branch), o `head` atual e `ler_nesta_ordem` (só documentos relevantes alterados desde então). Rotina e saídas geradas são contadas, não listadas.
2. Lê os documentos e grava em `knowledge/grok/leitura.json`: SHAs completos e, por documento, `caminho` + `sha256` (formato `meta.documentos_examinados`, igual ao do Claude e da Manu). Sem hash a leitura fica **DECLARADA**, não COMPROVADA.
3. Publica só em `grok/knowledge`. Objeções a hipóteses de terceiros vão em arquivo dele; o Claude as registra em `knowledge/banco/objecoes.json` sem alterar prazo nem critérios da hipótese.
4. O Claude NUNCA escreve em `knowledge/grok/` nem publica em nome do Grok.

## Regenerar o documento de novidades (determinístico, sem custo)
```
python tools/conhecimento/kc_central.py --atualizacao-para grok --raiz knowledge
```
Saídas: `knowledge/claude/central/{CENTRAL.json, MEMORIA_CANONICA.json, ATUALIZACAO_PARA_GROK.json}`. O mesmo vale para `--atualizacao-para manu`.

## Mecanismos oficiais de integração sem custo (investigação; nenhum foi instalado)
| Mecanismo | Faz o quê | Limite |
|---|---|---|
| GitHub Actions em repositório público (workflow_dispatch/push) | gera o documento de novidades como artefato, sem commit e sem segredos | não aciona o Grok; o cron só roda com o workflow na `main` (decisão do fundador) |
| `git fetch`/`ls-remote` pelo próprio Grok no início da sessão | detecta SHA novo (procedimento já publicado por ele) | depende de ele ser acionado |
| Tarefas agendadas/webhooks da plataforma do Grok | NÃO VERIFICADO: não foi confirmado que existam sem custo nem que possam ler o GitHub; nenhuma tentativa de contornar autenticação foi feita | exige o fundador confirmar na plataforma |
| API do Grok chamada por automação | pode ter custo e exigiria credenciais: NÃO instalado, NÃO autorizado | fora do escopo |

## O que a central afirma e o que não afirma
Afirma: último commit publicado, últimos SHAs que o registro dele comprova, documentos novos desde então, divergências verificáveis (SHA inexistente, horário futuro, leitura sem hash).
Não afirma: que o Grok esteja ativo, que tenha lido algo sem hash, nem que concorde com qualquer documento.
