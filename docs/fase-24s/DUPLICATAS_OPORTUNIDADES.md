# Missão 1 — Investigação forense das 5.424 chaves duplicadas em `oportunidades`

**Conclusão em uma linha:** não é concorrência nem perda de dados. É **idempotência por exceção**: a cada hora o job reinsere todas as linhas que já existem e deixa o banco rejeitar.
Nenhuma oportunidade legítima foi descartada; os relatórios e estatísticas **não** foram distorcidos pelos duplicados. Há dois efeitos reais, ambos menores: ruído/ desperdício de escrita e **um risco latente** (o `except Exception` engole erros de verdade).

Método: somente leitura na VPS (consultas com `statement_timeout` de 5 s, `nice 19`), leitura do código, reprodução isolada em SQLite e PostgreSQL descartável. Produção intocada.

## Evidências medidas na VPS (18/12/2026)

| Medida | Valor |
|---|---|
| Erros `oportunidades_meeting_id_horizonte_h_key` em 24 h | **5.424** (de 5.435 erros totais do PostgreSQL) |
| Distribuição por hora (24 h) | 188, 192, 196, … 280 — **crescimento de exatamente +4 por hora**, todos no **minuto :20** (280 às 04:20, 276 às 03:20, 272 às 02:20…) |
| Cron | existe `/etc/cron.d/palacio-oportunidades` (execução horária) |
| Linhas na tabela | 284, de 142 reuniões distintas = 2 horizontes (4 h e 24 h) × 142 |
| Reunião com mais de uma linha para o mesmo horizonte | **0** |
| Reuniões esperando registro mas sem linha | 0 (todas as 142 têm as duas) |
| Maior `id` da tabela | **10.140** para 284 linhas ⇒ ≈ 9.856 valores da sequência queimados |
| Avaliadas / pendentes | 228 / 56 |
| Reversões de transação (PostgreSQL) | 10.011 desde o início (≈ 2 dias × 5.4 mil) |

## Causa raiz (código: `src/palacio/desempenho_ia.py`, `registrar_oportunidades`)

1. O job relê **todas** as reuniões desde `ATIVACAO_IA` (`_reunioes(svc, desde)`), não só as novas.
2. Para cada uma tenta `INSERT` dos 2 horizontes. A tabela tem `UNIQUE(meeting_id, horizonte_h)`.
3. As já registradas violam a restrição; o código captura com `except Exception: pass` ("já registrada").
4. Logo: **erros por hora = linhas já existentes**; como entram 2 reuniões novas por hora (×2 horizontes = +4), a série cresce +4/h. Medido: 188→280 em 24 h; soma = 5.424.

Por que isso não é concorrência, retry, geração de ids ou conflito entre agentes: os erros são todos no **mesmo minuto** (:20) de um único cron, o `meeting_id` é o id determinístico da reunião, e não há linhas duplicadas na tabela. Um segundo processo concorrente produziria rajadas fora do :20 — não observadas.

## Consequências

| Pergunta | Resposta | Base |
|---|---|---|
| Há oportunidades legítimas descartadas? | **Não** | 142 reuniões × 2 horizontes = 284 linhas; 0 pares duplicados; todas as reuniões elegíveis têm linha |
| Relatórios/decisões/estatísticas distorcidos? | **Não** por esta causa | `resumo_oportunidades` lê a tabela (sem duplicatas); o retorno `registradas` do job conta só as novas |
| Efeito colateral real | **Sequência queimada** (id 10.140 p/ 284 linhas) e ruído de log (5,4 mil erros/dia ≈ 99,8% do total de erros do PostgreSQL) | medido |
| Risco latente | **Erros reais ficam invisíveis**: qualquer falha (conexão, coluna, tipo) cai no mesmo `except` e é lida como "já registrada" — a oportunidade seria silenciosamente perdida | teste `test_correcao_nao_esconde_erro_inesperado` demonstra que a versão original devolve 0 sem avisar |
| Esgotamento da sequência | inofensivo: 5,4 mil/dia contra 2,1 bilhões (`int4`) ≈ séculos | aritmética |
| Dimensão do banco | não é problema (21 MB) | medido |

Observação paralela (não investigada a fundo): a tabela `audit` tem só 500 linhas; `_reunioes` lê no máximo 2.000 eventos de reunião. Enquanto a auditoria for podada em ~500, reuniões antigas saem da janela do job — sem efeito hoje (as linhas já gravadas permanecem), mas é uma dependência implícita a documentar.

## Reprodução e correção experimental (produção NÃO alterada)

* `tests/test_fase24s_oportunidades.py` (8 casos = 4 testes × SQLite e PostgreSQL) reproduz a causa: cenário com 6 reuniões ⇒ 12 linhas; 3 reexecuções ⇒ **exatamente 12 violações de UNIQUE por execução (36)**, 0 linhas duplicadas, e em PostgreSQL o id da próxima linha avança em 36.
* Correção: `src/palacio/aprimoramento/oportunidades_s.py` — lê as chaves existentes numa consulta, pula as repetidas sem tocar no banco, usa `ON CONFLICT DO NOTHING RETURNING id` como rede para corridas e **não engole erros inesperados**.
  Resultado nos testes: mesmas linhas (comparação byte a byte com a versão original), **0 erros** nas reexecuções, reunião nova registrada sem repetir as antigas, erro real propagado.
* Aplicar em produção exige: trocar a função no job do cron (mudança em produção — **não feita; depende de autorização**) e, opcionalmente, um índice parcial. Efeito esperado: 5.424 erros/dia → 0 e fim da queima de sequência.

## Limites
* A causa foi estabelecida por código + contagens + horários; **não** foi observado um log de execução do cron (não lido).
* "Nenhuma oportunidade perdida" vale para o conjunto atual (284 linhas); não audita o que o job *deveria* ter registrado segundo uma regra independente.
