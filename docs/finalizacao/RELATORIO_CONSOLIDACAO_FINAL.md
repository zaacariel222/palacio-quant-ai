# Relatório de consolidação e evolução (21/12/2026)

Umbrella: `claude/entrega-validacao-final` (backend, repositório público) e `claude/painel-competencia` (frontend, repositório privado). Somente simulação. A `main` não foi tocada, não houve deploy, não houve chamada paga, nada foi alterado na VPS, nenhum histórico foi apagado. Nada aqui é promessa de rentabilidade.

## 1. O que foi entregue (M1 a M7)

| Missão | Entrega | Estado |
|---|---|---|
| M1 consolidação | Umbrella com `correcao-dirigida-h1-h2` + hml-prejuizos, conhecimento, estatistica-piloto, einstein, custos-execucao, baixa-frequencia + M3, M4, M5, M2. Colisão de nomes de módulos (`motor` etc.) resolvida com prefixos `cp_`/`ec_`/`un_`/`m5_`/`pr_`. Duplicidade de `executar.py` em `research/` resolvida no teste. | Feito |
| M2 segurança | H-1/H-2/D-9/B-1/B-3 revalidados; B-2 (falha fechada) e B-4 (revisor ≠ autor, prova gravada) corrigidos; orçamento de IA: reserva por bytes, trava persistente, reserva atômica com fsync, repetição de rede só para DNS/conexão recusada; D-9 com desempate na consulta; testes de concorrência, queda, rede, reinício. Detalhe: `M2_SEGURANCA_ESTABILIDADE.md`. | Feito, com pendências abaixo |
| M3 universidade | 24 agentes, histórico por hash, leave-one-out, classificação, rebaixamento só como recomendação, nível 6 pronto (não executado). `UNIVERSIDADE_DOS_AGENTES.md`. | Feito |
| M4 economia | Custo por agente/decisão, memoização do backtest compartilhado (saídas idênticas), dimensionamento de VPS, orçamentos US$ 5/20/100 simulados. `ECONOMIA_E_EFICIENCIA.md`. | Feito |
| M5 rentabilidade | 3 hipóteses novas pré-registradas antes de rodar; coletor prospectivo manual; protocolo congelado com hash. `RENTABILIDADE_M5.md`. | Feito, coleta real NÃO executada |
| M6 painel | Resumo, competência, painel dos 24 agentes e estratégias avaliadas; validado em 375, 390 e 430 px (sem rolagem horizontal). | Feito, ver limite |
| M7 auditoria | Auditoria independente de quem não implementou; achados corrigidos ou listados abaixo. | Feito |

## 2. Testes

- Backend, suíte completa local na umbrella (após merge do M2): **1779 passaram, 20 puladas, 2 falharam**, 71 min. As 2 falhas eram de integração e foram corrigidas na causa: (a) `test_economia` importava `executar`, nome que existe em 3 pastas de pesquisa (carregamento por caminho com nome único); (b) o simulador da Guarda do piloto A/E não informava agente e chamada, então a reserva em voo não casava com o registro e o gasto contava duas vezes (0,5003 > 0,50). Após a correção a simulação fecha em 0,4999. Esses testes e os adjacentes foram rerodados (22 + 62 passaram). **A suíte completa não foi rerodada após as últimas correções**; foram rerodados só os arquivos afetados e os novos (`test_auditoria_final.py`, 3 testes).
- 20 testes dependem de PostgreSQL/Redis e rodam só no CI.
- Frontend (`npx vitest run`): **135 passaram, 0 falhas** (17 arquivos).
- Intermitências: os agentes rodaram 5 vezes seguidas, sem repetição automática, H-1/H-2, B-1/B-3, D-9 e 7 arquivos de resiliência/soak, sem variação. `test_hml_engenheiro_candidata` (8 min) e `test_fase24o_autonomo` rodaram 1 vez. Nenhum teste intermitente foi encontrado; a meta de 5 execuções NÃO foi atingida nesses dois.
- CI (GitHub Actions, com PostgreSQL, Linux e Windows): `d03140d` falhou só nas 2 falhas de integração acima (1791 passaram, 2 falharam); **`0c86fe0` e `321a223` passaram nos 3 trabalhos** (windows, contêiner, suíte completa).

## 3. Auditoria independente: achados e situação

Corrigidos nesta entrega (teste vermelho antes, verde depois): identidade do revisor (U+200B e compatibilidade NFKC contornavam "revisor ≠ autor"); "perdas evitadas/causadas" contavam o ganho do agente; queda no meio da gravação de uma reserva inutilizava a Guarda; testes de integração acima.

**Abertos, nenhum com gravidade alta** (não escondidos):
1. Independência do revisor continua parcialmente nominal: um teste trivial (`assert True`) em arquivo novo passa; homoglifos de outros alfabetos não são unificados; `origem` é declarada pelo chamador.
2. ~~Reserva em voo sombreada por linha antiga do livro~~ **FECHADA** (22/12): a reserva grava o tamanho do livro (`n_livro`) e só casa com linhas gravadas depois dela.
3. ~~Tetos de US$ 0,50/dia e US$ 5/mês só na Guarda da avaliação~~ **FECHADA para o gateway**: `TETO_DURO_DIA_USD`/`TETO_DURO_MES_USD` limitam `cost_ceiling` e `monthly_ceiling` acima de qualquer valor de ambiente ou painel (testes de US$ 20 atualizados). **Resta:** o consumo da produção somado à avaliação paga na Guarda ainda é informado à mão pelo operador.
4. ~~Congelamento não verificado em execução~~ **FECHADA em parte**: `avaliar()` e `coletar()` chamam `verificar_congelamento()` (hash do protocolo ancorado no código + hash do código congelado) e recusam se algo mudou; tag git de âncora externa `prospectivo-congelado-2026-12-21`. **Resta:** lock de arquivo do coletor, cadeia sem âncora do último registro e a regra "nunca na VPS/agendado" por disciplina.
5. Rótulos da Universidade sugerem mais do que a evidência ("EM TREINAMENTO" = há bateria de código; lições "validadas" estão dentro do ruído).
6. `ctid` no PostgreSQL não é ordem de inserção (efeito prático desprezível; comentário impreciso).
7. Não verificados: PostgreSQL real, concorrência real entre processos em `pago_t`, alinhamento do leave-one-out com dados reais recomputados.

## 4. Antes e depois

| Item | Antes | Depois |
|---|---|---|
| H-1/H-2, D-9, B-1, B-3 | abertos | corrigidos, 5 execuções limpas |
| B-2, B-4 | abertos | corrigidos (com a ressalva 1 acima) |
| Estouro do teto de IA | possível (0,0598 contra 0,05 em teste) | reserva por bytes + trava; ressalvas 2 e 3 |
| Estratégias aprovadas | 0 | **0** (7 avaliadas, todas reprovadas) |
| Agente com valor estatístico | 0 | **0** |
| Resultado do sistema original (histórico simulado) | líquido −US$ 743,51 (bruto −135,58; custos 607,93) | igual (não houve nova operação) |
| Painel do fundador | só o antigo | 4 blocos novos, dados reais ou "NÃO VERIFICADO" |

## 5. Respostas

Estão em `DIAGNOSTICO_FINAL.md`. Resumo: não há evidência de que os 24 agentes sejam necessários; nenhum demonstrou utilidade estatística; custo mínimo R$ 136,75/mês sem IA paga (R$ 161,75 a 164,25 com IA no teto de US$ 5); nenhuma vantagem financeira demonstrada; o obstáculo é a ausência de vantagem bruta comprovada com dados limpos; dinheiro real continua bloqueado.

## 6. Recomendação para a próxima fase

1. Acumular dados prospectivos (a partir de 2026-12-16) sob o protocolo congelado, com a coleta manual e autorizada pelo fundador, e ler 30/60/90 dias só como sinal de reprovação precoce, não como prova.
2. Manter os agentes em treinamento e a Universidade só como recomendação; não criar agentes novos.
3. Fechar antes: ressalvas 1 a 4 (principalmente impor o teto duro de IA no gateway e ancorar o hash do protocolo em um commit/tag).
4. Decisões do fundador: renovar a VPS antes de 14/01/2027, guardar `.env`/chave fora da VPS, revogar a chave de IA exposta, backup e monitor externos, aceitar o teto mecânico de US$ 0,50 ou autorizar o pré-registro de um novo piloto A/E, autorizar (ou não) qualquer merge na `main`.
5. Não operar dinheiro real.

## 7. Limites desta validação

- Painel validado só com dados do harness estático em 375/390/430 px; largura de desktop larga NÃO foi verificada (o painel do navegador só chega a ~490 px) e não foi testado contra o backend real.
- Nenhuma chamada paga: custos por agente de IA seguem NÃO VERIFICADOS.
- Todo resultado histórico é exploratório: o histórico inteiro já foi consultado.
