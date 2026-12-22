# Matriz de componentes (verificação individual com evidência executada)

Branch `claude/operacao-e2e` (base `claude/operacao-conclusao` ddc4ce6), 22/12/2026. Ambiente: Python 3.12.10, Windows, `pytest -p no:cacheprovider -W ignore`,
SQLite descartável, corretora falsa (`tests/fake_testnet.py`), sem rede, sem chaves reais. Simulação apenas.

Níveis: IMPLEMENTADO / TESTADO LOCALMENTE / TESTADO EM AMBIENTE ISOLADO / INSTALADO / COMPROVADO EM OPERAÇÃO REAL.
**Nenhum componente aqui é "COMPROVADO EM OPERAÇÃO REAL"**: o teste oficial de 30 dias (início 16/12/2026) não terminou e não foi tocado.
Todas as variantes PostgreSQL dos testes foram **puladas** (`PALACIO_TEST_DATABASE_URL` ausente): só SQLite foi exercitado aqui.
Classificação: APROVADO / APROVADO COM RESSALVAS / REPROVADO / NÃO VERIFICADO / BLOQUEADO.

| Componente | Código | Comando de evidência (resultado) | Nível | Classificação | Ressalva |
|---|---|---|---|---|---|
| Backend (API) | `api/app.py`, `service.py` | `test_service_api test_system test_platform test_integration_ports`: 37 passed, 7 skipped (PG) | TESTADO LOCALMENTE | APROVADO COM RESSALVAS | PostgreSQL não exercitado; nada de produção lido |
| Frontend | repo privado separado (não publicado) | `test_fase08_frontend`: 4 passed; contrato em `docs/FRONTEND_INTEGRATION.md` | contrato TESTADO LOCALMENTE | NÃO VERIFICADO (UI) / contrato APROVADO | a interface em si não foi aberta nem testada aqui; domínio web não alcança a API (memória do projeto) |
| Login / acesso | `auth.py` | `test_access test_fase064_multiusuario`: 52 passed, 1 skipped (PG) | TESTADO LOCALMENTE | APROVADO COM RESSALVAS | JWT/JWKS simulados (sem Supabase real) |
| Banco de dados | `db.py`, `store.py` | coberto por todas as suítes (SQLite); transação/serialização em `test_protection` | TESTADO LOCALMENTE | APROVADO COM RESSALVAS | PostgreSQL (produção) não testado nesta missão |
| Carteira simulada | `simulation/broker.py` | `test_risk test_protection test_protecao_nativa test_nao_operar`: 76 passed; E2E `fluxo_completo`, `retorno_apos_reinicializacao` | TESTADO EM AMBIENTE ISOLADO | APROVADO | |
| Motor de risco | `risk/engine.py`, `limits.py` | mesmos 76 + E2E `dados_incorretos`, `saldo_insuficiente` | TESTADO EM AMBIENTE ISOLADO | APROVADO | não alterado; nenhum defeito achado |
| Execução simulada | `simulation/broker.py`, `exchange/contas_testnet.py` | `test_fase10_testnet test_m2_resiliencia_testnet test_fase24q_executor test_fase11_carteiras`: 70 passed; E2E `ordem_duplicada`, `falha_parcial_preenchimento` | TESTADO EM AMBIENTE ISOLADO | APROVADO | corretora é FALSA; Testnet real não usada nesta missão |
| Stop-loss | `broker.protect`, `contas_testnet.vigiar` | `test_protection` (stop funciona em HALT, cotação velha não dispara); E2E `fluxo_completo`, `parada_global` | TESTADO EM AMBIENTE ISOLADO | APROVADO | |
| Parada de emergência / global | `service.emergency_stop/resume`, `parada_emergencia` | `test_final_parada` (no grupo de recuperação: 133 passed, 7 skipped); E2E `parada_global` | TESTADO EM AMBIENTE ISOLADO | APROVADO COM RESSALVAS | por desenho a parada bloqueia COMPRAS; saída/stop-loss continua permitida (evidenciado). Quem espera "tudo parado" deve usar liquidação. Efeito em produção NÃO VERIFICADO. **Revisão independente:** o cenário E2E `parada_global` cobre a parada por conta; o E2E monta `ContasTestnet` sem a injeção `parada_global` do Service real (service.py:99). Com a fiação real a compra em HALT foi recusada (script `docs/revisao/revsec_scripts/rs_ofensivo_e2e.py`); a prova de ponta a ponta com a fiação de produção NÃO foi incorporada ao E2E. Backup: `backup_contas.verificar` detecta corrupção, não adulteração (manifesto sem HMAC dentro do próprio pacote) |
| Reconciliação | `contas_testnet.reconciliar`, `broker.reconcile` | `test_fase10_testnet`, `test_auditoria_externa`; E2E `processo_interrompido_e_retomada` | TESTADO EM AMBIENTE ISOLADO | APROVADO | ordem de resultado desconhecido exige conciliação humana (desenho) |
| Controle de gastos (guarda de custos) | `ai/gateway.py`, `custos.py` | `test_custos_execucao test_resumo_fundador test_m2_orcamento test_fase24t_pago test_m6_orcamento`: 91 passed | TESTADO LOCALMENTE | APROVADO COM RESSALVAS | tetos testados com contabilidade falsa; nenhuma chamada paga feita |
| Painel do proprietário | `resumo_fundador.py`, `painel_operacional.py`, `api` | mesmos 91; E2E `fluxo_completo` lê `wallet()`/`health()` após o encerramento | TESTADO LOCALMENTE | APROVADO COM RESSALVAS | exibição no front não verificada |
| Logs / trilha de auditoria | `store.log`, `audit_ok`, trilha por conta | `test_fase10_testnet` (`trilha_integra`), `health()['audit_ok']` | TESTADO LOCALMENTE | APROVADO COM RESSALVAS | rotação de logs: `logging max-size 10m` no compose (não verificado em operação) |
| Backups / restauração | `backup_contas.py`, `infra/backup.sh` | `test_ensaio_restauracao test_ensaio_perda_total test_fase064_backup_contas test_backup_externo_vps test_copia_externa`: 29 passed; E2E `restauracao_de_backup` (corrompe, restaura, sha256 confere, pacote adulterado recusado) | TESTADO EM AMBIENTE ISOLADO | APROVADO COM RESSALVAS | backup externo NÃO INSTALADO; dump PG só na mesma VPS; restauração real nunca feita em produção |
| Recuperação após reinício | `service.py`, broker/store | `test_fase24p_recuperacao test_resilience test_recuperacao_ambiente`; E2E `retorno_apos_reinicializacao`, `processo_interrompido_e_retomada` | TESTADO EM AMBIENTE ISOLADO | APROVADO | kill simulado (objeto descartado/processo), não queda real de VPS |
| Monitoramento (vigia, batimento) | `vigia_trabalhador.py`, `infra/monitor/batimento.py`, `alertas.sh` | `test_vigia test_soak_autonomia test_fase24o_autonomo test_m11_autonomia`: 60 passed; `test_batimento` | TESTADO LOCALMENTE | APROVADO COM RESSALVAS | vigia NÃO INSTALADO em produção; monitor externo NÃO INSTALADO; alerta sem destino configurado |
| Reinício automático | Docker `unless-stopped`, auto-encerramento 900 s, `Vigia` | `test_vigia` (limites 3/h, 6/dia, desistência) | TESTADO LOCALMENTE (vigia); INSTALADO só Docker + 900 s (segundo documento) | APROVADO COM RESSALVAS | queda real nunca exercitada; unhealthy não reinicia |
| Integração dos agentes | `orchestrator/*`, `agents/*` | `test_fase063_agentes test_pipeline test_fase24p_integracao test_homologacao_integrada test_fase24x_produto`: 76 passed, 1 skipped; E2E `fluxo_completo` (relatórios dos agentes; todos WAIT sem IA) | TESTADO EM AMBIENTE ISOLADO | APROVADO COM RESSALVAS | no modo regras os agentes só reportam WAIT; decisão real de compra no E2E é SINTÉTICA; qualidade do sinal não provada aqui |
| Falhas de conexão | `service.py`, `contas_testnet.py`, `data/binance.py` | E2E `perda_de_conexao`; `test_m2_resiliencia_testnet`, `test_service_api::survives_exchange_outage` | TESTADO EM AMBIENTE ISOLADO | APROVADO | |
| Autonomia 24 h contínua (real) | — | só simulação acelerada (`test_soak_*`) | SIMULAÇÃO ACELERADA | NÃO VERIFICADO | sem registro real; ver `PACOTE_IMPLANTACAO_E_REVERSAO.md` |
| Dinheiro real | — | `checar_destino`/`DinheiroRealBloqueado` testados; `health().real_money` False | BLOQUEADO POR DESENHO | BLOQUEADO | fora de escopo |

## Teste E2E (ambiente isolado)
`research/homologacao/operacao/e2e_cenarios.py` (+ `e2e_executar.py`), `tests/test_op_e2e.py` (12 passed), evidência: `research/homologacao/operacao/e2e_evidencias.json`.
11 cenários, todos APROVADOS: fluxo_completo, perda_de_conexao, processo_interrompido_e_retomada, dados_incorretos, ordem_duplicada,
saldo_insuficiente, retorno_apos_reinicializacao, falha_parcial_preenchimento, parada_global, restauracao_de_backup, venda_duplicada.
Cada JSON traz as verificações nomeadas e a referência dos testes equivalentes já existentes na suíte.

Limites honestos do E2E: a decisão de compra é injetada (análise real = WAIT sem IA); corretora falsa; a "falha parcial" usa uma subclasse da corretora falsa
(`FakeParcial`); o "kill" é descarte do objeto sem fechamento limpo, não encerramento de processo do sistema operacional (este está em `test_fase24p_recuperacao::test_kill_externo_pelo_pid_no_meio_do_ciclo`).
