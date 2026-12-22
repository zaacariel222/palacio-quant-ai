# Relatório — integração, prova de sincronização e evolução (2026-12-22)

Somente simulação. Sem produção, VPS, `main`, dinheiro real, credenciais financeiras ou chamadas pagas. Tetos US$ 0,50/dia e US$ 5/mês intactos.

## Missão 1 — consolidação
Branch experimental de integração: `claude/integracao-m9-m10-m11` = `claude/entrega-final-2` (M6 revisor, M6 orçamento/coletor, M8 pesquisa) + M9 (evolução cognitiva) + M10 (inteligência coletiva) + M11 (Central). Três merges sem conflito; 2.128 testes coletados, sem colisão de nomes. Única mudança em arquivo existente: lista de branches do `validacao-24r.yml` (para o CI rodar nelas) e `evolucao` na lista protegida do teste de isolamento (nenhum código oficial o importa). Nada foi para `main`.

## Missão 2 — memória da Manu
Lidos, no commit exato, `knowledge/manu/` (6 arquivos: estado, relatório .json/.md, hipóteses .json/.md, inventário), em `4d925c09fc18102fc9ab7f2bab2b216dae8ed545` e, incrementalmente, em `820bc5e3d112b8fa3426aa35390b1c00aaa3b21c` (só 3 arquivos mudaram; as condições das 4 hipóteses não foram alteradas, só uma fonte complementar foi acrescentada à H-02).
Recibos: `knowledge/claude/recibos/leitura-manu-<sha40>.json` (autor, SHA completo, documentos com sha256, horário UTC, divergências, resultado). Divergências: H-02 ambígua (fonte da série de reservas), H-04 sem limiar numérico; a "verificação do recibo" declarada pela Manu às 02:59Z é anterior à existência do recibo. As 4 hipóteses entraram como **abertas**; nenhuma previsão virou fato. Publicado em `claude/knowledge` (endereço estável), `claude/m11-central-conhecimento` e na integração.

## Missão 3 — 98,18% (detalhes: `docs/homologacao/M10_INVESTIGACAO_98_18.md`)
Reproduzido: 162/165. Erros: `contestacao-06` (empate 2×2 contado como erro), `-10` e `-11` (nenhum agente acertou; veredito contrário à própria justificativa). Calculadora explica exatamente 3 itens (p exato 0,25). Supervisor: +1 item (p 1,0); como votante, efeito 0. O resultado é **in-sample** (desenho definido vendo os 165 itens). Sem vazamento de gabarito no prompt; há fusão sutil de acertos pelo corretor em 20 itens (voto cego 94,5% vs 95,8%). Conselho vs voto simples: 4×0, McNemar exato p = 0,125, IC de Newcombe inclui 0; o IC "que exclui 0" do M9 era Wald com 4 discordâncias (inválido). Conclusão: efeito possível, **não demonstrado**. Critérios não alterados; exercícios da Manu não usados.

## Missão 4 — Universidade / exercícios
Pronto: `kc_importador.validar_exercicios` (gabarito obrigatoriamente fora do repositório; recalcula expressões com avaliador AST seguro; sinaliza ambiguidade e contaminação). **Os 40 exercícios não estão na branch da Manu** (nenhum arquivo `exercicios/`); sem eles não há como validar cobertura, duplicidade ou o EX-018. Dependência registrada em `knowledge/pendencias/PENDENCIAS_HUMANAS.md`. Nenhum exercício consumido.

## Missão 5 — memória coletiva
`kc_memoria.py`: recebida, verificada, hipótese aberta/confirmada/rejeitada/inconclusiva/não verificável, lição candidata, lição validada. Lição exige ≥ 2 hipóteses confirmadas distintas e avaliadas por alguém diferente do autor; lição validada exige outro validador + experimento independente e **continua `operacional: False`**. Nenhuma função da central cria regra operacional.

## Missão 6 — autonomia
Detecção incremental por SHA (só o que mudou), classificação relevante × rotina × saída gerada, `[skip-sync]` só vale para saídas geradas, o que a própria inteligência publica não gera pendência dela, gravação atômica/trava/versão otimista, histórico encadeado, reconstrução a partir do Git. Workflow experimental somente leitura (`conhecimento-sync.yml`); `ci.yml` intocado.
**Auditoria independente** (revisor que não implementou): 10 achados; corrigidos e testados — filtro de segredos burlável, texto externo gravado sem filtro, `confirmar_retorno` forjável, `[skip-sync]` escondendo mudança relevante, nomes acentuados/arquivos removidos, imutabilidade/avaliador, documentos malformados, dono do registro, critério da "ida".

## Primeira comunicação bidirecional — evidência
| Direção | Evidência | Estado |
|---|---|---|
| Manu → Claude | commit `4d925c09…` em `manu/knowledge`; leitura com hash em `knowledge/claude/leitura.json`; recibo | **COMPROVADA** |
| Claude → Manu (publicação) | `knowledge/claude/respostas/para-manu__<sha40>.json` em `claude/knowledge` | **PUBLICADA** |
| Manu leu a resposta | `knowledge/manu/leitura.json` @ `79df683` (03:22:21Z) com sha256 das duas respostas; reconferido pelo Claude (`confirmar_retorno`: ref da Manu, hash recalculado do Git, posterior à resposta) | **CONFIRMADA** |
Sincronização nas duas direções **comprovada em Git real** (latência observada ≈ 12 min entre recibo e leitura da Manu; uma só medição). Ainda NÃO comprovado: Grok. Prova automatizada em repositório Git local (`test_fluxo_manu_publica_claude_estuda_responde_e_manu_identifica`) é simulação, não integração real.

## Limites
Grok sem pasta `knowledge/grok/` (capacidade NÃO VERIFICADA); latência real da Manu NÃO MEDIDA; Actions por push ≈ minutos (estimativa).
