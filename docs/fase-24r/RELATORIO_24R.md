# Relatório da Fase 24-R — Validação operacional e inteligência real

Branch: `claude/fase-24r-validacao` (sem merge, sem deploy, sem PR; sem produção alterada, sem serviço reiniciado, sem custo, sem chamada paga, sem dinheiro real).
Documentos irmãos: `VALIDACAO_LINUX.md`, `INTELIGENCIA_AGENTES.md`, `CAPACIDADE_VPS.md`, `PLANO_SOMBRA.md`.
Convenção: **MEDIDO** = executado e observado; **ESTIMADO** = calculado a partir de medições; **NÃO VERIFICADO** = não foi possível comprovar.

## Resumo executivo

| Missão | Resultado | Status |
|---|---|---|
| 1. Suíte em Linux | **748 passed, 0 skipped, 0 failed** com PostgreSQL 17 + Redis 7; contêiner descartável: 16/16 sondas | MEDIDO (runner GitHub Actions, não a VPS) |
| 2. Inteligência dos agentes | Cálculo e recusa de dado ruim: 100% nas baterias de regras com dados reais. Agentes de IA: **não avaliados** | MEDIDO / NÃO VERIFICADO |
| 3. Falsos positivos/negativos | 0 FP e 0 FN em 4.627 janelas reais; v4 detecta 11 de 12 tipos de corrupção injetada a 100% e o 12º (lacuna) a 89,7% por limite do corruptor (v1: 3 tipos a 100%) | MEDIDO |
| 4. SQLite | causa do crescimento achada; consulta O(n) removida na versão experimental; +24,8% → +12,1% no ciclo | MEDIDO (1 execução por configuração) |
| 5. Capacidade da VPS | cabe em recursos; risco é contenção de CPU pelo Ollama; achado: 5.424 erros/24 h de chave duplicada | MEDIDO |
| 6. Plano de sombra | plano escrito; mecanismos novos ainda a implementar; nada instalado | PLANO |
| 7. Viabilidade econômica | competência técnica ≠ financeira; sem evidência de lucro | abaixo |

## Missão 1 — resumo
Detalhes em `VALIDACAO_LINUX.md`. Defeito real encontrado e corrigido: a imagem Docker padrão do sandbox não tinha pytest. Os caminhos POSIX (`flock`, `setrlimit`) nunca tinham sido executados e agora têm execução comprovada.

## Missão 3 — resumo
Detalhes em `INTELIGENCIA_AGENTES.md`. Ponto forte: a v4 não bloqueou nenhum dado real legítimo (inclusive os 40 maiores movimentos da história). Ponto de atenção: a v4 **recusa janelas com lacuna real**
(4,6% das janelas de 150 candles históricas têm alguma; paradas da exchange). É escolha conservadora e correta para decidir, mas reduz a disponibilidade de sinal; a v1 aceitava esses dados.

## Missão 4 — SQLite: por que 595 ms viraram 830 ms

**Diagnóstico** (`diagnostico_sqlite.py`, 300 ciclos, mercado sintético, SQL cronometrado por instrução):

1. **Causa do crescimento (corrigida na versão experimental).** `Ambiente._reuniao_existente` fazia `SELECT ... FROM audit WHERE event='meeting' AND payload LIKE ... AND payload LIKE ...` a cada ciclo: varredura de **todas** as reuniões, custo proporcional ao histórico (18,7 ms por chamada no ciclo 270–300, e subindo).
2. Crescimento residual (**não corrigido; código de produção**): a leitura de `audit` por `events(event, since, limit)` (7,7 ms/chamada aos 300 ciclos) e o aumento dos `INSERT INTO events` (0,06 → 0,11 ms).
3. **Custo fixo dominante (não cresce, mas é 80% do tempo):** ~90 `INSERT … ON CONFLICT` em `agent_state` e 72 `COMMIT` **por ciclo**, cada um autocommit com `synchronous=FULL` (0,7 ms cada ⇒ ~3,5 s a cada 30 ciclos só nisso), mais ~115 leituras de `agent_state`.
4. Planos de consulta: `resultados_ate` e `semelhantes_ate` fazem `SCAN predictions` (sem índice por símbolo/vencimento) — irrelevantes hoje (a tabela está vazia no experimento) mas **crescerão** em produção; `recall` e `audit` usam índice.
5. Crescimento do banco: ~21 MB em 300 ciclos (≈70 KB/ciclo, igual ao 24-Q). Memória: sem vazamento observado (pico de heap 18 MB em 500 ciclos, 24-Q).

**Mudança experimental** (apenas `homologacao/ambiente.py`; `store.py` de produção intacto): índice em memória das reuniões, montado do banco uma vez por processo e atualizado a cada reunião; opção `indice_reunioes=False` restaura a consulta original.
Equivalência provada por teste (`test_indice_de_reunioes_equivale_a_consulta_original`) e reconstrução após perda de checkpoint (`test_indice_e_reconstruido_do_banco_apos_reinicio`).
Também foi medido, **mas não ativado**, `PRAGMA synchronous=NORMAL`.

| Configuração | média ciclos 0–30 | média ciclos 270–300 | variação | SQL total na janela final |
|---|---|---|---|---|
| Original | 287,7 ms (outra execução: 262,6) | 359,0 ms (outra: 340,9) | **+24,8%** (outra: +29,8%) | 6,08 s |
| Com índice (`synchronous=FULL`) | 289,4 ms | 324,4 ms | **+12,1%** | 5,03 s |
| Índice + `synchronous=NORMAL` | 140,8 ms | 205,2 ms | +45,7% (base menor) | 1,76 s |

* A consulta O(n) saiu do topo (de 562 ms por 30 ciclos para zero). O ganho absoluto no ciclo 270–300 é ~35 ms (≈10%) e **aumenta com o tempo** (a consulta original é linear).
* `NORMAL` corta o tempo à metade, mas **reduz durabilidade** (um corte de energia pode perder as últimas transações; no modo WAL o banco não corrompe). Isso toca a trilha de auditoria; **decisão do fundador**, não aplicada.
* Ressalvas: **uma execução por configuração** (variação entre execuções da original: ±10%); máquina Windows de desenvolvimento, não a VPS; mercado sintético. Os números de 595/830 ms de 24-Q eram de 500 ciclos; aqui 300 ciclos e outra janela, então **não são diretamente comparáveis em valor absoluto**, só em tendência.
* Recomendação para produção (requer autorização e mudança no motor, portanto fora desta fase): agrupar as gravações de `agent_state` por ciclo em uma transação e criar índice `predictions(symbol, correct, due_ms)`.

## Missão 7 — Viabilidade econômica

**Competência técnica ≠ competência financeira.** Esta fase comprova que o sistema é *robusto* (748 testes em dois sistemas, recusa de dado ruim, isolamento, trilha de auditoria). Nada disso mede se ele *ganha dinheiro*.
Evidência financeira existente (24-M, exploratória, 01/03/2025–15/12/2026, custo 0,15% por lado): **todas as estratégias foram reprovadas e ficar em caixa venceu todas**
(estratégia líquida −7,44%; Mega Brain −3,70%, p ajustado 0,307; SMA100 −12,62%, com 11,27% do patrimônio consumido em custos; comprar e manter 50/50 −41,77%).
A hipótese B continua oficialmente reprovada. Nenhum agente teve contribuição estatística demonstrada.

**Evidência que falta**
1. Resultado **fora da amostra** em dados que ninguém usou para ajustar nada: o período reservado (a partir de 16/12/2026), aberto uma única vez, com critérios pré-registrados (`protocolo.py`; hash dos critérios registrado).
2. **Amostra suficiente.** A produção faz ≈ 20 operações por 30 dias. Aritmética ilustrativa (premissas **hipotéticas**, não medidas): se o retorno líquido médio por operação fosse 0,3% e o desvio 3%, seriam necessárias ≈ (1,96·3/0,3)² ≈ 384 operações para distinguir o efeito do acaso ao nível de 5% — cerca de 19 meses ao ritmo atual. **Em 30 dias não se conclui nada sobre rentabilidade.**
3. Custos reais de execução (spread, deslizamento, taxa) em conta real — só existe simulação.
4. Comportamento em regimes diferentes (alta, queda, lateral) — a amostra recente é uma só.

**Protocolo científico independente (sem acessar a reserva agora):** usar `docs/fase-24p/PROTOCOLO_PESQUISA_RENTABILIDADE.md` — hipótese e métrica pré-registradas, comparação contra caixa e contra comprar-e-manter,
correção para múltiplas comparações (Holm), um único acesso à reserva depois do encerramento do teste oficial (≥ 15/01/2027), publicação do resultado **qualquer que seja**.
Esta fase **não leu** nenhum dado a partir de 16/12/2026 (o leitor descarta e há teste).

**Custos e sustentabilidade com R$ 500 de capital** (valores conhecidos; câmbio e preço futuro da VPS **NÃO VERIFICADOS**):

| Item | Valor | Peso sobre R$ 500 |
|---|---|---|
| VPS (≈ R$ 121/mês; expira 14/01/2027 sem renovação automática) | R$ 121/mês | **24% ao mês** |
| IA, teto de política | US$ 5/mês (≈ 157 ciclos completos do conselho a US$ 0,032) | proporcional ao câmbio |
| Custo de negociação | 0,15% por lado | 0,30% por ida e volta |

Para apenas **empatar** com a VPS, o capital precisaria render ≈ 24% ao mês **antes** de IA e taxas — retorno que nenhum resultado medido sustenta, e que
incentivaria exatamente o que é proibido (alavancagem, mais risco para recuperar prejuízo). Portanto, com R$ 500, **a operação não é financeiramente sustentável**; o valor do projeto hoje é de
pesquisa e engenharia. Isso é aritmética de custos, **não** previsão de retorno: não se presume retorno positivo nem negativo para o futuro.
Dinheiro real permanece desativado.

## Decisões que são do fundador
1. **VPS**: renovar ou não (expira 14/01/2027). Não foi tocada.
2. **`synchronous=NORMAL`**: aceitar perder durabilidade da última transação em troca de ~2× de velocidade? Hoje fica em FULL.
3. **Aplicar à produção** o índice de reuniões / agrupamento de gravações (muda o motor; exige autorização).
4. **Erro de chave duplicada em `oportunidades`** (5.424/24 h): mandar investigar na produção.
5. **Iniciar a sombra de 14 dias** (autorização + data), ver `PLANO_SOMBRA.md`.
6. **Autorizar (ou não) uma bateria paga e pré-orçada** para avaliar o conselho de IA (Missão 2 pendente).
7. Política para janelas com lacuna: a v4 recusa; aceitar a perda de disponibilidade?

## O que NÃO foi feito / NÃO verificado
* Nenhum agente de IA avaliado; nenhuma afirmação de "inteligência comprovada".
* Banco PostgreSQL da produção: tamanho e crescimento não medidos; Ollama: pico não medido.
* Otimização de `agent_state`/`COMMIT` (80% do tempo) **não implementada** (exigiria mudar o motor ou a semântica de recuperação).
* Sombra não instalada. Docker não instalado em lugar nenhum.
* Execuções de SQLite: uma por configuração.

## Reprodução
`PALACIO_DADOS_REAIS=<pasta com *_1h.csv e fear_greed.json> python research/fase24/excelencia_24r/{validar_detectores_reais,bateria_inteligencia}.py`;
`python research/fase24/excelencia_24r/diagnostico_sqlite.py 300 saida.json {original|indice} {FULL|NORMAL}`; Linux: push na branch dispara `validacao-24r.yml`.
