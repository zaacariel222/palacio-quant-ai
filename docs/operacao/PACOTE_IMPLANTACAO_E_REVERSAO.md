# Pacote de implantação e reversão (autonomia 24 h) — PREPARADO, NÃO EXECUTADO

Branch `claude/operacao-e2e`, 22/12/2026. Simulação apenas (Binance Spot Testnet, sem dinheiro real).
**Nada aqui foi aplicado na VPS, em produção ou em `main`.** Complementa (não substitui)
`docs/finalizacao/PACOTE_IMPLANTACAO.md`, `docs/fase-24x/IMPLANTACAO_E_ROLLBACK.md`, `docs/finalizacao/INSTALACAO_MONITOR_E_BACKUP.md`.

## 0. Regra de calendário (inegociável)
- Teste oficial de 30 dias em curso (início 16/12/2026; avaliação a partir de 15/01/2027). **Não implantar, não reiniciar o
  trabalhador e não alterar a VPS antes disso sem autorização escrita do fundador** (mudaria o sistema em teste).
- A VPS expira em 14/01/2027 13:24 UTC: renovar é pré-requisito do fundador (ver `docs/finalizacao/PACOTE_IMPLANTACAO.md`).

## 1. Níveis de evidência usados
IMPLEMENTADO (código existe) < TESTADO LOCALMENTE (teste automatizado, mundo falso) < TESTADO EM AMBIENTE ISOLADO
(execução ponta a ponta em pastas/banco descartáveis) < INSTALADO (ativo na VPS) < COMPROVADO EM OPERAÇÃO REAL
(registro real e datado). **Nenhum mecanismo abaixo tem registro de operação real de falha seguida de recuperação**;
"soak" é simulação acelerada com relógio e falhas sintéticas e não prova funcionamento contínuo real.
O estado "INSTALADO" vem apenas dos documentos de 19–20/12 (`docs/finalizacao/AUTORRECUPERACAO.md`, `MONITORAMENTO.md`),
lidos da VPS por outra missão; **esta missão não leu a VPS** (proibido): onde o documento é a única fonte, está marcado.

## 2. Inventário de autonomia 24 h

| Mecanismo | Código | Nível | Sustentação (teste/registro) | Observação |
|---|---|---|---|---|
| Reinício do contêiner que termina (`restart: unless-stopped`) | `docker-compose.yml` | INSTALADO (segundo AUTORRECUPERACAO.md, imagem `82f58e3`); queda real nunca exercitada (contagem de reinícios 0) | `infra/check.sh` (mata o PID do trabalhador no CI de compose) | não reinicia contêiner `unhealthy` |
| Escritor único com concessão de 30 s | `src/palacio/db.py`, `service.py` | INSTALADO (doc) + TESTADO LOCALMENTE | `tests/test_fase24p_recuperacao.py` (kill externo pelo pid), `tests/test_protection.py::test_process_without_the_lease_cannot_write` | |
| Auto-encerramento do trabalhador após 900 s sem avanço | `src/palacio/__main__.py` (`HUNG_AFTER`) | **NÃO VERIFICADO NO CÓDIGO** (revisão independente: `HUNG_AFTER` não existe nesta branch; o mecanismo vigente é o Vigia) | contagens de testes citadas podem divergir (test_vigia 12, test_soak 19) | Docker recria o processo |
| Vigia do trabalhador (thread do stop-loss 300 s, limite 3 reinícios/h e 6/dia, escalada, bloqueio de compras) | `src/palacio/vigia_trabalhador.py`, ligado em `__main__.py:36` | IMPLEMENTADO + TESTADO LOCALMENTE; **não instalado** (a imagem em produção é anterior) | `tests/test_vigia.py` (11), `tests/test_soak_autonomia.py` (17): rodados 60 passed junto de `test_fase24o_autonomo`/`test_m11_autonomia` | só entra com a implantação do commit final |
| Detecção de rede/exchange fora: ciclo isolado por ativo, espera dobra até 900 s, nenhuma ordem às cegas | `service.py`, `exchange/contas_testnet.py` | TESTADO LOCALMENTE + TESTADO EM AMBIENTE ISOLADO | `tests/test_service_api.py`, `tests/test_m2_resiliencia_testnet.py`, E2E `perda_de_conexao` (`research/homologacao/operacao/e2e_evidencias.json`) | ordem de resultado desconhecido nunca é reenviada; conta para e exige conciliação humana (por desenho) |
| Reconciliação periódica da Testnet | `contas_testnet.py::reconciliar` | INSTALADO (doc: batimento `testnet` ativo) + TESTADO | `tests/test_fase10_testnet.py`, `test_auditoria_externa.py` | bloqueio novo `protecao_falhando` NÃO instalado |
| Backup diário do PostgreSQL + restauração semanal do dump | `infra/backup.sh`, timer `palacio-teste-restauracao` | INSTALADO (doc; última execução 17/12) | `tests/test_ensaio_restauracao.py` | na mesma VPS: não protege contra perda da VPS |
| Backup das carteiras de conta (SQLite, manifesto+sha256, restauração em pasta vazia) | `src/palacio/backup_contas.py` | TESTADO EM AMBIENTE ISOLADO | `tests/test_fase064_backup_contas.py`, E2E `restauracao_de_backup` | serviço `backup-contas` aparece em `infra/docker-compose.vps.yml` |
| Backup externo cifrado (fora da VPS) | `infra/backup_externo_vps.sh`, `infra/copia_externa.ps1` | IMPLEMENTADO + TESTADO LOCALMENTE; **NÃO INSTALADO** | `tests/test_backup_externo_vps.py` (7), `tests/test_copia_externa.py` (8); `BACKUP_24H.md` diz "não testado: rclone/provedor real/systemd/VPS" | exige decisões do fundador (provedor, chave) |
| Monitor externo (dead-man switch) | `infra/monitor/batimento.py` | IMPLEMENTADO + TESTADO LOCALMENTE; **NÃO INSTALADO** | `tests/test_batimento.py` (6) | sem ele, queda/expiração da VPS não avisa ninguém |
| Alertas na VPS (`alertas.sh`, supervisão por Telegram) | `infra/alertas.sh`, `infra/supervisao/` | INSTALADO (doc), canal de envio incompleto: `/root/palacio-alertas.env` ausente segundo MONITORAMENTO.md; teste de Telegram em 17/12 | `infra/supervisao/test_supervisao.py` | só avisa, não corrige |
| Supervisor independente (travado, mudo, disco, memória) | `resiliencia/supervisor_independente.py` | IMPLEMENTADO + TESTADO LOCALMENTE, sondas injetadas; **nenhum processo o executa** | `tests/test_fase24n_resiliencia.py` | |
| Limites de memória/CPU | `infra/docker-compose.vps.yml` (`mem_limit`: worker 1g, api 1g, redis 128m, backup 256m) | IMPLEMENTADO; instalação NÃO VERIFICADA | — | Redis 64 MB no compose base |
| Limite/observação de disco e memória no painel | `painel_operacional.py` (`memoria`), `alertas.sh` (disco) | TESTADO LOCALMENTE (painel) | `tests/test_resumo_fundador.py` e painel | |
| Autorrecuperação com procedimentos | `autonomo/autorrecuperacao.py` | IMPLEMENTADO; procedimentos são funções injetadas (**simulado**) | `tests/test_fase24o_autonomo.py` | "100% recuperado" mede lógica, não serviço real |
| Soak 24 h / 7 d / 30 d | `resiliencia/soak.py`, `laboratorio_falhas.py` | SIMULAÇÃO ACELERADA (não é funcionamento contínuo real) | `tests/test_soak_autonomia.py`, `test_soak_mutantes.py` | |
| Restauração automática do banco corrompido; troca automática de servidor; reinício de contêiner unhealthy | — | INEXISTENTE | — | exige pessoa |

## 3. Inicialização (referência; NÃO executar antes de 15/01/2027 sem autorização)
Ambiente local isolado (verificação, sem tocar produção):
```bash
python -m venv venv && venv/bin/pip install -e ".[dev]"
PYTHONPATH=src python research/homologacao/operacao/e2e_executar.py     # E2E isolado, grava e2e_evidencias.json
PYTHONPATH=src python -m pytest -p no:cacheprovider -W ignore -q tests/test_op_e2e.py
```
Implantação real (somente por ordem do fundador, depois do teste oficial): seguir `docs/finalizacao/PACOTE_IMPLANTACAO.md`
(commit final inteiro, `docker compose ... up -d api worker telegram`, janela entre :20 e :40 de cada hora).

## 4. Recuperação (referência existente)
- Trabalhador caiu: Docker recria; ao voltar, a concessão expira em 30 s, o novo processo assume, recarrega a carteira e concilia a Testnet.
  Ordem sem resposta permanece bloqueada até conciliação (E2E `processo_interrompido_e_retomada`).
- Vigia estourou o limite de reinícios: compras bloqueadas (`halt`) e alerta; **só uma pessoa libera** (`resume`, que exige reconciliação do livro).
- Perda de pasta de contas: `python -m palacio.backup_contas` (restaurar) em pasta VAZIA; contas da Testnet ficam travadas (marca `RESTAURADO`) até conferência.
- Perda total: `docs/finalizacao/PERDA_TOTAL.md`, `docs/fase-24x/RECUPERACAO_DE_DESASTRES.md` (ensaio em `tests/test_ensaio_perda_total.py`).

## 5. Monitoramento (o que existe vs. o que falta)
Existe: `/health`, healthchecks do Docker, `alertas.sh`, supervisão com Telegram (na VPS). Falta, e depende do fundador: monitor externo
(dead-man switch), backup externo, canal de alerta configurado (`/root/palacio-alertas.env`, `PALACIO_ALERTA_WEBHOOK`).

## 6. Reversão passo a passo (da implantação futura; texto-guia, nada executado)
1. Antes: `git status --short` na VPS (há alterações locais: **nunca** `git reset --hard`/`git clean`); `git diff > /root/local-AAAAMMDD.patch`.
2. `$DC exec -T backup sh /backup.sh once`; `docker tag palacio-quant-ai:latest palacio-quant-ai:antes-op`;
   `docker save ... | gzip > /var/lib/palacio-24k/rollback/imagem-antes-op.tar.gz`.
3. Gatilhos de reversão: `/health` != 200 por 5 min; reunião da hora seguinte ausente; stop-loss sem cotação; divergência de reconciliação; suíte/CI vermelha.
4. Voltar: `docker tag palacio-quant-ai:antes-op palacio-quant-ai:latest`; `$DC up -d api worker telegram`; `git checkout <commit anterior>` apenas do que o deploy tocou. **Atenção (revisão independente):** este passo diverge do `infra/rollback.sh` ensaiado, não reverte bancos nem barreira e pode colidir com alterações locais na VPS; preferir `infra/rollback.sh`;
   conferir `/health`, `python -m palacio healthcheck`, reconciliação da Testnet. Detalhes e ensaio: `docs/fase-24x/IMPLANTACAO_E_ROLLBACK.md`, `docs/rc1/ROLLBACK_PLAN.md`, `.github/workflows/ensaio-rollback.yml`, `infra/rollback.sh` (ensaiado em CI, não na VPS).
5. Depois: registrar horário em `docs/fase-24/ACOMPANHAMENTO.md`; acompanhar 24 h.

## 7. Checklist (marcar só com evidência)
- [ ] Teste oficial encerrado (15/01/2027) e fundador autorizou por escrito
- [ ] VPS renovada (vence 14/01/2027) — **fundador**
- [ ] CI verde no commit a implantar; suíte completa local verde
- [ ] Backup do banco + imagem anterior salvos fora do contêiner
- [ ] Alerta com destino configurado (Telegram/webhook) — **fundador**
- [ ] Monitor externo contratado/instalado — **fundador** (NÃO VERIFICADO / não instalado)
- [ ] Backup externo cifrado instalado e restauração mensal testada — **fundador** (chave privada fora da VPS)
- [ ] Vigia do trabalhador no commit implantado; 1 queda real exercitada e registrada (até lá: NÃO COMPROVADO EM OPERAÇÃO REAL)
- [ ] Sem chave de dinheiro real em nenhum `.env` (Testnet apenas); `real_money` = false em `/health`
