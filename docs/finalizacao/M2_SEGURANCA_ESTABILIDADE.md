# Missão 2 — Segurança e estabilidade (branch `claude/m2-seguranca`)

Somente simulação; transportes falsos; nenhuma chamada paga, rede, chave ou deploy. Python 3.12, `pytest -p no:cacheprovider -W ignore`.

## 1. B-2 e B-4 (autônomo)
| Item | Antes | Depois | Evidência |
|---|---|---|---|
| B-2 | teste de reprodução em caminho protegido fazia `Engenheiro.investigar` lançar `CaminhoProibido` | devolve `RECUSADO: ...` (falha fechada, sem exceção, nada executado) | `test_m2_b2_b4.py::test_b2_*` (4 caminhos); o teste que documentava a exceção virou `test_B2_CORRIGIDO_*` |
| B-4 | `revisor_id != autor` bastava; o revisor reexecutava com testes e casos do próprio gerador | `revisar(p, revisor_id, entradas=EntradasRevisor(...))`: exige (1) id não vazio e diferente do autor (normalizado), (2) testes/casos PRÓPRIOS com `origem == revisor_id`, (3) nenhuma sobreposição por nome ou conteúdo com o que o gerador forneceu, (4) testes do revisor passam no código corrigido. Sem isso: reprovada de imediato. A prova (ids, hashes, sobreposição, resultados) fica em `Veredito.prova` e persiste na candidata | `test_m2_b2_b4.py::test_b4_*` (revisor==autor com caixa/espaço, entradas copiadas, origem alheia, teste do revisor que falha, prova persistida, ciclo sem entradas vira REJEITADA) |

Teste vermelho antes: os testes B-4 falham na importação no código antigo (a API de independência não existia); o teste B-2 antigo exigia a exceção. Os testes existentes que esperavam aprovação passaram a fornecer `ENT_REV` (não foram enfraquecidos; os de rejeição seguem iguais).

## 2. Orçamento de IA (tetos US$ 0,50/dia e US$ 5/mês)
Caminhos auditados: `ai/gateway.py` (produção), `ai/providers.py`, `cognicao/pago_t.py` (Guarda da avaliação). Resultado: vermelho no código antigo -> verde (`tests/test_m2_orcamento.py`, 15 testes; 9 vermelhos antes).

| # | Caminho que podia gastar além do teto | Evidência antes | Correção |
|---|---|---|---|
| 1 | Reserva de entrada = caracteres//3; JSON denso/não latino custa até ~1 token por byte, então a cobrança passava da reserva | gasto 0,0598 contra teto 0,05 (+19,5%); 0,032 contra 0,03 em 12 threads | limite superior = bytes UTF-8 + 64 (Gateway e `estimar_maximo`) |
| 2 | Provedor cobra acima do reservado (saída > max_tokens): nada reagia | só documentado ("0,54 no ataque simulado") | reconciliação com o custo real (gravado, nunca escondido) + trava persistente no banco: toda chamada paga seguinte é recusada até `liberar_trava` humano; sobrevive a reinício. Na Guarda: a execução para na hora |
| 3 | `http_post` repetia após `URLError` qualquer (conexão fechada depois do envio): duas cobranças sobre uma reserva | teste de 2 tentativas | só repete DNS/conexão recusada (nada foi enviado) |
| 4 | Guarda lia o livro uma vez e cacheava: dois processos/instâncias gastavam o mesmo saldo | 2ª reserva passava | reserva atômica sob trava de SO (threads+processos), releitura incremental, reserva gravada e `fsync` ANTES da chamada |
| 5 | Queda/falha de gravação depois de chamada paga apagava o gasto | gasto sumia no reinício | reserva aberta (sem linha no livro) continua contando o máximo; chave ausente devolve a reserva (prova de que nada saiu) |
| 6 | Cobrança acima do máximo reservado na avaliação | ia em frente | para a execução, custo real fica no livro |

Já corretos (testes de regressão adicionados): reserva persistida no banco sobrevive a reinício no meio da chamada; falha ao gravar a reserva impede a chamada; falha ao atualizar mantém o valor reservado; concorrência de 12 threads com barreira.
Limite honesto: um provedor que minta sobre `input_tokens` além dos bytes enviados ou exceda `max_tokens` pode estourar UMA chamada; ela é detectada, registrada pelo custo real e trava as seguintes. Os tetos 0,50/5,00 vêm de `PALACIO_AI_MAX_*` e do painel; `central.py` ainda descreve 0,66/20 em texto. Não imponho teto duro no código (mudaria testes e produção): decisão do fundador.

## 3. Concorrência, queda, rede, reinício (`tests/test_m2_resiliencia_testnet.py`, 9 testes)
8 threads/mesma decisão = 1 ordem; 2 contas em paralelo; stop-loss concorrente com vigilância = 1 venda; rede cai antes e volta (nenhum reenvio automático de resultado desconhecido); resposta perdida resolvida por consulta; corretora fora por 4 ciclos sem vender/comprar às cegas e retomada com 1 venda; reinício com ordem `enviando` em instância NOVA do `ContasTestnet` (chegou: 1 venda; não chegou: 0 vendas e fica a conciliar). Todos passaram sem mudança no código da testnet (já estava correto); único defeito: D-9.

## 4. D-9 reforçado
`ORDER BY criada_em DESC` nas três consultas ganhou desempate `rowid DESC` (SQLite) / `ctid DESC` (PostgreSQL). Vermelho antes (`['o0'..'o4']` em vez de `['o4'..'o0']` com instantes iguais, simulando outro processo), verde depois. Ressalva: `ctid` não é ordem de inserção garantida no PostgreSQL; o ideal é uma coluna sequencial (migração, não feita).

## 5. Intermitências (5 execuções seguidas por arquivo, sem retentativa)
| Arquivo | Execuções | Falhas |
|---|---|---|
| test_correcao_h1_h2, test_correcao_b1_b3, test_fase10_testnet, test_final_parada, test_fase10_exportacao, test_fase10_sma2050, test_fase24n_resiliencia, test_soak_autonomia, test_soak_mutantes, test_hml_hierarquia | 5 cada | 0 |
| test_hml_engenheiro_candidata | 1 (8 min cada; interrompi as demais) | 0 |
| test_fase24o_autonomo | 1 (24 passed) | 0 |
| test_m2_* | 1-2 | 0 |
Cobertura de 5x NÃO atingida para hml_engenheiro_candidata, fase24o_autonomo, test_fase24o*/m2_b2_b4 (lentos).
Nenhuma variação observada. Causa-raiz de D-9 (7/120 anteriormente) segue sendo o empate de relógio, agora coberto também na consulta. Observação de desempenho: testes de sandbox (`test_correcao_b1_b3` ~2 min, `test_hml_engenheiro_candidata` ~8 min, `test_fase24u_aprendizado` coleta ~1-3 min) são lentos nesta máquina (baseline igual: `test_coleta_soma_gasto...` passou de 110 s também sem as minhas mudanças), não intermitentes. `test_final_parada` tem 2 testes pulados (parametrização PostgreSQL ausente); não investigados.

## 6. Revalidação H-1, H-2, D-9, B-1, B-3
`test_correcao_h1_h2` (37), `test_correcao_b1_b3` (23), `test_fase10_testnet` (40, inclui D-9) verdes em 5/5 execuções.

## 7. Pendências reais
- Suíte completa não rodada por mim (será pelo líder). `test_fase24o_autonomo.py` (24 passed) e `test_m2_b2_b4.py` (12 passed) rodados uma vez.
- Teto duro 0,50/5,00 no código e textos de `central.py` (0,66/20): decisão do fundador.
- Coluna sequencial para D-9 em PostgreSQL.
- Gerador de entradas independentes do revisor em produção (hoje o chamador as fornece; sem IA).
