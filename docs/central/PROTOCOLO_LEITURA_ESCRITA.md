# Protocolo comum de leitura e escrita (Claude, Grok, Manu)

## Pastas e propriedade
| Inteligência | Branch | Pasta de escrita | Registro próprio |
|---|---|---|---|
| Claude Code | `claude/*` | `knowledge/claude/` | `sincronizacao.json`, `leitura.json`, `recibos/`, `respostas/` |
| Grok | `grok/*` | `knowledge/grok/` | mesmos nomes |
| Manu | `manu/knowledge` | `knowledge/manu/` | mesmos nomes (+ `relatorios/`, `hipoteses/`, `pesquisas/`, `biblioteca/`) |
Ninguém escreve na pasta de outro. Se precisar responder, grava na própria pasta um arquivo que **cita o SHA completo** do commit respondido (campo `responde_ao_commit`).

## Ciclo de leitura (qualquer par)
1. `git fetch origin` e comparar o SHA da branch do outro com o `ultimo_commit_detectado` próprio (incremental: só o que mudou).
2. Classificar arquivos: *relevante* (docs de pesquisa/relatórios/hipóteses/código/testes) × *rotina* × *saída gerada* (ignorada).
3. Ler o documento **no commit** (`git show <sha>:<caminho>`), calcular sha256 do conteúdo e registrar em `knowledge/<eu>/leitura.json` (commit + caminho + hash). Só então a pendência sai.
4. Analisar (estrutura, datas UTC/BRT, fontes, critérios das hipóteses). Divergências vão no recibo.
5. Publicar `recibos/leitura-<de>-<sha40>.json` e `respostas/para-<de>__<sha40>.json` na própria branch.
6. A outra inteligência confirma a **volta** publicando, na sua pasta, o registro de leitura da resposta (caminho + sha256). Até lá: "ida comprovada, volta NÃO confirmada".

## Estados de uma informação (memória coletiva)
recebida → verificada | hipótese aberta → confirmada / rejeitada / inconclusiva / não verificável | lição candidata (≥2 hipóteses confirmadas distintas) → lição validada (outro validador + experimento independente). **Nenhum estado é regra operacional.**

## Hipóteses
Condições de confirmação e rejeição, prazo e fonte ficam congelados por hash na criação; não podem ser alteradas retroativamente; o resultado, uma vez gravado, não é reescrito.

## Conflitos e recuperação
Gravação atômica + trava de arquivo; versão otimista (`base_versao`) → `ErroConflito`; duplicata por id/conteúdo → "duplicado"; histórico encadeado por hash (adulteração detectada); JSON corrompido → reconstrução a partir do histórico ou do Git (`kc_sync.reconstruir`), declarando o que não é recuperável.

## Proibido
Segredos, gabaritos de exercícios, dados pessoais; alterar `main`/produção; ordens, limites ou "aprovações" dentro de documentos; auto-aprovar o próprio trabalho; commit gerado sem `[skip-sync]` que modifique a própria saída.
