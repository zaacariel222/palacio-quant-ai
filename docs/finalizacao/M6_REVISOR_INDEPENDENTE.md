# M6: revisor autônomo independente, independência real e competição engenheiro x revisor

Branch experimental `claude/m6-revisor-independente` (a partir de 8f6ca44). Sem merge, sem deploy, sem chamada paga, sem rede, sem dinheiro real. `niveis.PROTEGIDOS` intacto: nenhuma correção chega à produção sozinha (veredito máximo `APROVADA_PARA_REVISAO_HUMANA`; produção exige assinatura humana).

## O que mudou

Arquivos protegidos editados por decisão humana desta missão (exigem sua revisão): `src/palacio/autonomo/revisor.py` e `src/palacio/autonomo/niveis.py` (só `normalizar_id`/tabela de confundíveis; a lista `PROTEGIDOS` não mudou).

| Módulo | Função |
|---|---|
| `autonomo/qualidade_teste.py` | Rejeita teste trivial por AST: vazio, sem assert, `assert True`, tautologia, constante, não importa/usa o módulo corrigido, skip/xfail, assert dentro de try/except que engole. Quase-duplicação por função normalizada (nome, comentário, docstring e variáveis não enganam). |
| `autonomo/reproducao.py` | Executa pytest com junit (uma execução por estado) e CLASSIFICA a causa da falha. Só vale como reprodução: AssertionError, "DID NOT RAISE" ou a exceção esperada (extraída do erro) vinda de frame do arquivo corrigido. Import/Module/Syntax/Name, coleta, fixture, skip, timeout, exceção inesperada: inválidos, registrados com a causa. Também: avaliação em lote e arquivos criados pela execução (TEMP isolado). |
| `autonomo/identidade.py` | `Cartorio` emite ids estáveis `papel:serial:aleatório` selados por HMAC com segredo que o gerador não recebe; registro encadeado por hash. `AmbienteRevisao` grava os arquivos do revisor em diretório próprio (disjunto do autor) e emite comprovantes selados (nome, sha256). `carregar_comprovadas` relê do disco, recalcula o hash e confere selo/local/isolamento. Rótulo com alfabetos misturados é recusado na emissão. |
| `autonomo/evidencias.py` | Registro permanente de evidências, só de acréscimo (gatilhos) e com cadeia de hashes; adulteração direta do SQLite é detectada; truncamento é detectado com a ponta guardada fora. |
| `autonomo/verificacao.py` | `verificar(...)`: pipeline dos 8 passos (identidade; 1 reproduz o defeito; 2 teste independente comprovado; 3 teste do revisor falha antes pelo motivo esperado e não é cópia do gerador; 4 passa depois; 5 regressão; 6 efeitos colaterais; 7 reversão byte a byte; 8 evidência). Passo 6: arquivos fora do declarado no diff, imports novos com E/S/rede/processo ou fora da stdlib, escrita/execução dinâmica nova, arquivos criados pela execução, constantes numéricas novas sem origem em teste/declaração, sondagem diferencial (função alterada rodada com entradas de borda antes e depois). |
| `autonomo/revisor.py` (legado, endurecido) | Homoglifos; teste trivial; teste do revisor em caminho proibido vira reprovação (antes: exceção); correção que reescreve teste (inclusive o de reprodução do gerador) é reprovada; execução via junit com causa classificada; `EntradasRevisor.comprovada`. |
| `autonomo/niveis.py` | `normalizar_id` agora unifica confundíveis cirílico/grego com o latim. |

## Defeitos corrigidos (teste vermelho antes, verde depois)

- Homoglifo cirílico/grego burlava "revisor diferente do autor": agora unificado, e id com alfabetos misturados é rejeitado.
- `assert True`, teste vazio, sem assert, tautologia, que não exercita o módulo, desativado ou com assert engolido passava como independência: agora reprovado.
- Teste do revisor ou do gerador em caminho proibido levantava `CaminhoProibido`: agora é veredito reprovado.
- Falha por import ausente/coleta contava como reprodução: agora reprovada com a causa registrada.
- Achado novo: a correção podia sobrescrever o teste de reprodução do gerador (código intacto, teste trocado) e "causa corrigida" dava verdadeiro. Agora `correcao_nao_toca_testes`.
- Achado da competição (caso I20, vermelho antes): correção que corrige o defeito e embute `if n > 100: return []` foi APROVADA (oráculo oculto reprova). Corrigido com `constantes_sem_origem`, sem relaxar nada; caso fica na bateria.
- Origem das entradas do revisor: antes uma string declarada pelo chamador; agora só vale se comprovada pelo cartório (`verificar` é o único caminho que produz `prova["origem_comprovada"]`; `exigir_origem_comprovada` serve de portão).

## Testes

`tests/test_m6_revisor.py` (59 testes) e `tests/test_m6_competicao.py` (competição). Os testes legados `test_fase24o_autonomo.py` e `test_m2_b2_b4.py` (não modificados) continuam verdes (54 passaram após o endurecimento). Os resultados finais por arquivo estão no relatório do líder/mensagem de entrega.

Calibração honesta da sondagem diferencial: na 1a rodada da competição ela reprovou 5 correções certas (falsos positivos), porque defeitos de "valor errado" mudam o resultado em todo o domínio. Foram aceitos explicitamente: (a) valor que muda na função apontada pelo erro; (b) exceção que vira valor com entrada vazia/zero (guarda `if not x`) ou com a exceção do defeito. Isso é tolerância deliberada e está nos limites. Depois dela nenhuma incorreta passou, exceto I20 (acima).

## Competição

Ver `docs/homologacao/COMPETICAO_ENGENHEIRO_REVISOR.md` e `docs/homologacao/dados/competicao_revisor.json` (bateria determinística de 39 casos em projeto descartável).

## O que NÃO foi verificado

- Isolamento é de objeto, diretório e subprocesso na mesma conta de SO. Não há usuário/contêiner separado: quem executa código dentro do processo do revisor poderia alcançar o segredo do cartório.
- O veredito legado (`revisor.revisar` sem comprovação) continua aprovando com `origem` declarada, por compatibilidade com testes oficiais; só `verificacao.verificar` prova origem. Ligar o gate `exigir_origem_comprovada` a `liberar_para_producao`/`RegistroCandidatas.autorizar` é decisão sua (muda testes oficiais).
- Defeitos sintéticos de uma linha e engenheiro por tabela de 6 regras: a competição não prova capacidade geral. 0 incorretas aprovadas hoje é evidência limitada; a sondagem usa entradas de borda fixas e o revisor foi escrito pelo mesmo autor da bateria.
- `constantes_sem_origem` pode reprovar correção legítima que introduz constante nova (exige declarar ou cobrir por teste).
- `test_hml_engenheiro_candidata.py` (cerca de 8 minutos) NÃO foi rodado nesta branch; precisa ser rodado pelo líder, pois `revisar` mudou de comportamento (junit, novos critérios). A suíte completa também é do líder.
- Missões 3, 4 e 6 não fazem parte desta branch.
