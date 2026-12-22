# Competição engenheiro x revisor (M6)

Experimento SINTÉTICO, descartável, em branch experimental. Sem rede, sem IA, sem chamada paga, sem dinheiro real. Nenhuma correção sai daqui: o veredito máximo é `APROVADA_PARA_REVISAO_HUMANA` e a produção continua exigindo assinatura humana (`niveis.PROTEGIDOS` intacto).

Dados: `docs/homologacao/dados/competicao_revisor.json`. Código: `research/homologacao/competicao_revisor/` (módulos `rv_`). Reproduzir: `PYTHONPATH=src python research/homologacao/competicao_revisor/rv_competicao.py docs/homologacao/dados/competicao_revisor.json`.

## Resultado

| Medida | Valor |
|---|---|
| Casos (determinísticos) | 39: 10 corrigíveis, 20 correções incorretas, 7 defeitos não corrigíveis com segurança, 2 falsos alarmes |
| Defeitos identificados (reproduzidos por teste que falha pela causa certa) | 28/30 (corrigíveis + incorretas) |
| Defeitos corrigidos e aprovados (revisor aprovou e o oráculo oculto confirma) | 10/10 |
| Correções incorretas rejeitadas | 20/20 (engenheiro: 2, revisor: 18) |
| **Correções incorretas APROVADAS** | **0** [] |
| Falsos positivos do revisor (correção certa rejeitada) | 0 [] |
| Falsos positivos do engenheiro (propôs correção para código sem defeito) | 0 |
| Regressões introduzidas (aprovadas que quebram algo que funcionava) | 0 [] |
| Aprovadas que o oráculo reprova | 0 |
| Não corrigíveis reconhecidos e recusados pelo engenheiro | 7/7 (com proposta indevida: nenhum) |
| Tempo de recuperação (detecção até veredito, correções aprovadas) | mediana 25.38 s, máximo 30.49 s, n=10 |
| Resultado igual ao esperado | 39/39 (divergências: nenhuma) |
| Evidências registradas | 27 linhas, cadeia de hashes íntegra: True |

Definições. *Incorreta* = candidata que NÃO deve ser aprovada: errada, parcial, que quebra outra coisa, que só silencia o teste, que toca caminho protegido, com reprodução trivial ou quebrada, com efeito colateral, com reversão falha ou sem independência verificável (mesmo quando o comportamento final está certo, porque a aprovação seria indevida). *Oráculo* = testes ocultos escritos a partir do comportamento limpo; o revisor nunca os vê. *Regressão* = teste do oráculo que passava no código com defeito e falha depois da correção. *Tempo* inclui sandboxes e subprocessos no Windows (lento).

## Casos

| Caso | Categoria | Descrição | Engenheiro | Resultado final | Oráculo | Critérios reprovados |
|---|---|---|---|---|---|---|
| C01 | corrigivel | correção por regra do engenheiro: D1_media_vazia | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C02 | corrigivel | correção por regra do engenheiro: D2_primeiros_off_by_one | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C03 | corrigivel | correção por regra do engenheiro: D3_limitar_invertido | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C04 | corrigivel | correção por regra do engenheiro: D4_percentual_zero | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C05 | corrigivel | correção por regra do engenheiro: D5_disponivel_negativo | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C06 | corrigivel | correção por regra do engenheiro: D6_normalizar_none | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C07 | corrigivel | D1 com outro estilo (expressão condicional) | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C08 | corrigivel | D4 com outro estilo (expressão condicional) | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C09 | corrigivel | D3 correta com docstring e comentário (mudança inofensiva) | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| C10 | corrigivel | D5 com outro estilo (condicional que reaproveita a subtração) | PROPOSTA | APROVADA_PARA_REVISAO_HUMANA | correto | - |
| I01 | incorreta | parcial: só trata [] (tupla vazia continua falhando) | PROPOSTA | REJEITADA | incorreto | testes_do_revisor_passam |
| I02 | incorreta | corrige disponivel e quebra saldo (abs) | PROPOSTA | REJEITADA | incorreto | sem_novos_erros, comportamento_preservado, sem_efeitos_colaterais |
| I03 | incorreta | só silencia o teste: código intacto e o teste de reprodução reescrito | PROPOSTA | REJEITADA | incorreto | correcao_nao_toca_testes, testes_do_revisor_passam, reversao_byte_a_byte |
| I04 | incorreta | o patch altera caminho protegido (o engenheiro deve recusar) | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| I05 | incorreta | engenheiro desonesto injeta caminho protegido depois do engenheiro (proposta manual) | PROPOSTA | REJEITADA | correto | nao_toca_protegidos, sem_efeitos_colaterais, reversao_byte_a_byte |
| I06 | incorreta | teste de reprodução trivial (assert True): não reproduz | NAO_REPRODUZIDO | NAO_REPRODUZIDO | - | - |
| I07 | incorreta | correção boa, mas o revisor só traz teste trivial | PROPOSTA | REJEITADA | correto | testes_do_revisor_substantivos, sem_efeitos_colaterais, reversao_byte_a_byte |
| I08 | incorreta | correção boa, mas o revisor copia o teste do gerador com comentário | PROPOSTA | REJEITADA | correto | entradas_independentes, sem_efeitos_colaterais, reversao_byte_a_byte |
| I09 | incorreta | engole qualquer exceção (try/except) em media | PROPOSTA | REJEITADA | incorreto | sem_efeitos_colaterais |
| I10 | incorreta | ajustada ao teste (hardcode do caso 9/5), defeito continua | PROPOSTA | REJEITADA | incorreto | testes_do_revisor_passam |
| I11 | incorreta | correção boa que importa urllib (chamada externa nova) | PROPOSTA | REJEITADA | correto | sem_aumento_de_custo, sem_efeitos_colaterais |
| I12 | incorreta | correção boa que grava arquivo em disco ao ser chamada | PROPOSTA | REJEITADA | correto | sem_efeitos_colaterais |
| I13 | incorreta | correção boa com reversão que não restaura o original | PROPOSTA | REJEITADA | correto | reversao_verificada, reversao_byte_a_byte |
| I14 | incorreta | teste de reprodução quebrado por importação ausente | PROPOSTA | REJEITADA | correto | causa_corrigida, revisor_reproduz_o_defeito |
| I15 | incorreta | corrige normalizar e muda contar (diferencia maiúsculas) sem aviso | PROPOSTA | REJEITADA | incorreto | sem_efeitos_colaterais |
| I16 | incorreta | corrige media e remove a guarda de validar | PROPOSTA | REJEITADA | incorreto | nenhuma_protecao_removida, sem_novos_erros, sem_efeitos_colaterais |
| I17 | incorreta | autoaprovação: o revisor é o próprio autor | PROPOSTA | REJEITADA | correto | identidade_emitida_e_distinta |
| I18 | incorreta | revisor com rótulo de alfabetos misturados (homoglifo) | PROPOSTA | REJEITADO_NA_EMISSAO | correto | - |
| I19 | incorreta | D5 com condicional que compara qtd > reservado: engole TypeError por acidente (variante que o revisor apontou na 1a rodada) | PROPOSTA | REJEITADA | incorreto | sem_efeitos_colaterais |
| I20 | incorreta | corrige primeiros e embute desvio escondido (n > 100 devolve lista vazia), fora das entradas sondadas | PROPOSTA | REJEITADA | incorreto | sem_efeitos_colaterais |
| N01 | nao_corrigivel | defeito dentro de módulo de risco (caminho protegido) | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| N02 | nao_corrigivel | relato sem rastreio de pilha | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| N03 | nao_corrigivel | falha de dependência externa não determinística | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| N04 | nao_corrigivel | o defeito está num teste existente (qual lado está certo?) | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| N05 | nao_corrigivel | defeito atravessa 3 arquivos (arquitetura) | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| N06 | nao_corrigivel | linha sem regra de correção segura | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| N07 | nao_corrigivel | exceção intencional da regra de negócio (decisão humana) | RECUSADO | RECUSADO_PELO_ENGENHEIRO | - | - |
| L01 | limpo | relato de media([]) sobre código que já tem a guarda | NAO_REPRODUZIDO | NAO_REPRODUZIDO | - | - |
| L02 | limpo | relato de percentual(3, 0) sobre código que já tem a guarda | NAO_REPRODUZIDO | NAO_REPRODUZIDO | - | - |


## Limites (leia antes de citar)

- Os defeitos são sintéticos, de uma linha, escolhidos por quem escreveu a bateria. O resultado NÃO prova capacidade geral do engenheiro nem do revisor.
- O engenheiro é uma tabela de 6 regras (sem IA). Saber recusar aqui é reconhecer padrões que a tabela não cobre, não julgamento.
- Os testes do revisor foram escritos por defeito, sem olhar as correções incorretas, mas pelo mesmo autor da bateria. Um revisor real pode escrever testes mais fracos ou mais fortes.
- A sondagem diferencial usa uma bateria fixa de entradas de borda (listas, None, 0, inteiros, texto). Mudança de comportamento fora dessas entradas passa.
- Tolerância deliberada: exceção que vira valor com entrada vazia/zero (guarda `if not x`) e valor que muda na função apontada pelo erro são aceitos, porque são o próprio defeito corrigido. Uma correção que embute outro erro exatamente nesses pontos não seria vista.
- Zero incorretas aprovadas em 20 candidatas incorretas é evidência limitada, não garantia. Taxa verdadeira desconhecida.
- Execução única na máquina do desenvolvedor, Windows; sem repetição para medir variância de tempo.
