# 24-X — segunda auditoria da memória de erros

Base: correções da 24-W (commit `9cf646a`). Sem IA, sem rede, sem dados reais. Caminhos relativos a `src/palacio/coletivo/`.
As linhas citadas são as do código **antes** da correção (`diario.py`, `memoria_erros.py`, `conhecimento.py`) ou do código congelado (`memoria.py`).
Testes: `tests/test_fase24x_memoria.py` (19 dos 20 casos falhavam antes da correção; o de isolamento já passava).

## Parecer

* A correção 24-W do G2 estava **incompleta**: ainda havia como uma lição não testada ou já reprovada chegar à decisão.
* `licoes_para_decisao` foi corrigida para os cenários abaixo.
* A camada congelada (`memoria.py`) continua permitindo contornar tudo. Ela **não** pode ser tratada como barreira de segurança.
* Nada em produção importa esta memória (`src/palacio` fora de `coletivo/` não a usa). Os consumidores são testes e scripts de `research/`.

## Caminhos de uma lição até uma decisão

| Caminho | Filtros | Situação |
|---|---|---|
| `diario.licoes_para_decisao` | dono, vigência, validação, integridade | corrigido; sem chamador de produção |
| `Memoria.promover` → `recuperar` / `conhecimento` (`memoria.py:139-162`) | só status e validade em texto | congelado; usado por `evolucao_24u/demonstracao.py` e testes |
| `memoria_tarefas.consultar_antes_da_tarefa` | exclui invalidada; devolve **hipóteses** | só testes; quem chama precisa filtrar pelo status |
| `fluxo.resolver(licoes=...)` → `memoria_controlada.filtrar` | status, vigência, números, contradição por `chave` | a origem é o chamador; só testes |
| `conhecimento.Conhecimento.para_agente` | estado, agente, validade | corrigido (M6) |
| `experimento_ae` (`memoria_para`) | textos fixos de `memoria_tarefas.LICOES` | não passa por `Memoria.promover` |
| `painel.montar` (`painel.py:13`) | status `validado` | só exibição; pode mostrar como "melhoria" o que o diário bloqueia |

## Achados graves

* **G1. Reprovação posterior não revogava** (`diario.py:41-42`). Validar, promover, e depois registrar validação `rejeitada` (regressão): a lição continuava chegando, pois bastava existir uma aprovada. **Corrigido:** vale a última validação conhecida na data.
* **G2. Segunda lição herdava a validação da primeira** (`diario.py:21-25` e `:42`). Com o erro já validado, `propor_licao` aceitava outro texto datado antes (ou no mesmo instante) da validação; `promover` aceitava; o texto nunca testado chegava à decisão. O mesmo por `publicar` direto. **Corrigido:** um erro sustenta uma lição viva; a validação precisa ser estritamente posterior à lição e à invalidação da anterior.
* **G3. A camada congelada aceita quase tudo** (`memoria.py:100-162`). Reproduzido: duas lições opostas ("sempre comprar" e "nunca comprar"), revisor `"PULSE "` aprovando o próprio agente `PULSE`, evidência vazia, validação datada em 2030: `promover` aceita e `recuperar` devolve as duas em 10/12/2026. `recuperar` também não filtra por agente. **Não corrigível (congelado).**

## Achados médios

* **M1. Fuso e formato de data** (`diario.py:36,41`; `memoria_erros.py:44-49`). Comparação de texto deixava entrar validação futura e ignorava invalidação já ocorrida. **Corrigido:** comparação por instante; `memoria_erros` grava em UTC.
* **M2. Registro ainda não atômico e sem trava** (`memoria_erros.py:44-49`; M10 da 24-W só tratava a categoria). Segredo na lição ou na causa deixava experiência/erro gravados e o reenvio era recusado. Dois escritores podiam bifurcar a cadeia de hash, sem conserto (só acréscimo). **Corrigido** em `registrar` e `propor_licao` (transação `BEGIN IMMEDIATE`).
* **M3. Autoaprovação disfarçada** (`memoria.py:104`): `"trend "` ou `"AUDITOR"` contavam como revisores independentes; evidência em branco era aceita. **Corrigido só no diário.**
* **M4. Memória adulterada era entregue**: `integra()` nunca era chamada antes de decidir. **Corrigido:** `licoes_para_decisao` levanta `RuntimeError`.
* **M5. Validade malformada nunca vencia** (`"sempre"`, comparada como texto). **Corrigido** no diário (recusa na origem e na entrega).
* **M6. `conhecimento.py:101-108` entregava validação futura**: consulta em 10/12 devolvia o que só foi validado em 20/12. **Corrigido.**
* **M7. Entradas que não são lição** (`incidente`, `experimento`) validadas chegavam como lição. **Corrigido.**
* **M8. Contradição entre lições de erros diferentes não é detectada.** As lições do diário não têm `chave`/`orientacao`, e o filtro de texto não entende sentido. **Aberto:** falsidade e contradição só se resolvem por teste da própria lição.
* **M9. O congelamento do A/E não cobre `memoria_tarefas.py`** (`experimento.py:42-44`). `MT.LICOES` é o texto das lições do piloto, e `confere_congelado` não perceberia uma mudança. **Não corrigido (protocolo congelado).** Recomendação: não editar `memoria_tarefas.py`, `leitor_t.py` nem os demais módulos importados até o piloto terminar.

## Achados menores e limites que ficam

* Numeração por `LIKE` (`diario.py:20-21`) podia colidir com id existente e derrubar o registro. Corrigido.
* A tabela `validacoes` não guarda qual texto foi testado. Publicação direta com data falsa, anterior a uma validação feita sem lição, ainda herda essa validação.
* Apagar o fim de uma tabela (removendo o gatilho) não é detectado por `integra()`: não há âncora externa. Reproduzido.
* Não há `UNIQUE` no banco; a proteção contra duplicata é por consulta. Chamadas diretas a `Memoria` por dois processos podem duplicar ou bifurcar.
* `invalidar` não exige quem invalida nem evidência; reversão bloqueia `promover` para o mesmo id, mas o texto pode voltar com id novo (e agora precisa de validação nova para chegar pelo diário).
* `Conhecimento` grava em arquivo sem trava entre processos (a adulteração é percebida só ao recarregar).
* Isolamento entre agentes no diário: comparação exata do nome; prefixos e variações de caixa não vazaram.

## Impacto no piloto A/E

* **Direto: nenhum.** Importar `experimento` carrega `memoria`, `memoria_tarefas`, `memoria_controlada`, `conselho_t` e `hierarquia`; não carrega `diario`, `memoria_erros` nem `conhecimento`.
* **Indireto: nenhum encontrado.** O piloto usa de `memoria` só `semelhanca`; as lições vêm de texto fixo e a promoção usa regra própria (`experimento.promover`). `confere_congelado()` é verdadeiro.
* Nenhum arquivo congelado foi alterado.

## Mudanças de comportamento

* `propor_licao` recusa segunda lição viva para o mesmo erro (antes criava) e validade ilegível ou já vencida.
* Datas gravadas pelo diário e por `memoria_erros` passam a UTC sem sufixo.
* `historico["evidencias_de_melhoria"]` lista só a última validação de cada erro, se aprovada.
