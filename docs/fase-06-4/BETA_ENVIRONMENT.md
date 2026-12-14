# Beta local — execução contínua, reinício e isolamento (Fase 06.4, 14/12/2026)

**Rótulo desta evidência: BETA LOCAL.** É o PC do proprietário, não um servidor. Somente simulação, sem dinheiro real e sem API paga. A IA está desligada e vale o modo de regras (`PALACIO_RULES_FALLBACK=1`).

A evidência de CI (run 49193527494) está **separada**, em `CI_EVIDENCE.md`. O CI prova que o código sobe e retoma num ambiente descartável; este documento mede o que aconteceu no ambiente que fica ligado.

Os arquivos de evidência estão em `docs/fase-06-4/evidencia-beta-local/` e não contêm caminhos locais nem dados pessoais.

## Processos e commits

| Processo | Endereço | Início (UTC) | Commit |
|---|---|---|---|
| API da beta + ciclo do conselho (24 agentes) | http://127.0.0.1:8000 | 03:04:52 | `93022e2` (backend `research/fase-06-4`) |
| API da beta, depois do reinício | http://127.0.0.1:8000 | 10:49:05 | `bb02c62` |
| Trabalhador de pesquisa (regras em observação) | — | 03:03:32 | `93022e2` (versão no `heartbeat.json`) |
| Trabalhador de pesquisa, depois do reinício | — | 10:48:26 | `bb02c62` |
| Frontend (vite) | http://127.0.0.1:5173 | 03:05:10 | `a36340e` (frontend `claude/integracao-backend-063`) |

**Configuração da API:**
- `SUPABASE_URL` do projeto oficial `oixtjkcognixmnlqncrr`;
- `PALACIO_ACESSO_CLIENTES` **não definido**, então o papel Cliente está fechado;
- banco SQLite local, portanto carteira por conta ativa.

## Navegador fechado → primeiro ciclo gravado depois

- **Navegador do ambiente fechado entre 03:08:24 e 03:08:37 UTC** (00:08 BRT). O painel de navegador do app foi fechado e nenhuma aba continuou aberta.
- A API e o trabalhador continuaram respondendo: `/health` deu 200 às 03:08:37 UTC.
- **Primeiro ciclo gravado depois disso, pela API da beta (commit `93022e2`):**

| Ativo | ID do ciclo | Gravado em (UTC) | Candle | Decisão |
|---|---|---|---|---|
| BTCUSDT | `3231c60a268d490798df374b15e8f34a` | 2026-12-14T04:21:27Z (01:21 BRT) | 03:00–04:00 UTC | WAIT (regras: TREND SELL, sem posição) |
| ETHUSDT | `4c1233dde0fd4801b5c8992d5e2f3e60` | 2026-12-14T04:21:32Z | 03:00–04:00 UTC | WAIT |

Os dois ciclos tiveram 24 relatórios cada. Todos os WAIT têm motivo gravado (`motivo_wait`).

## Interrupções medidas (não escondidas)

O Windows entrou em **espera moderna** várias vezes. A fonte é o log de energia em `energia_windows.txt`:
- de 03:30:58 a 04:21:20;
- de 04:21:52 a 04:55:07;
- de 04:55:38 a 05:35:33;
- de 05:35:33 a 10:18:27;
- de 10:21:43 a 10:45:36.

Consequências:

1. **API da beta.**
   - O ciclo do candle das 03:00 rodou às 04:21, quando o PC acordou: 21 minutos de atraso.
   - Os candles das 04:00 às 08:00 **não foram analisados**: o PC estava suspenso, e o serviço analisa só o último candle fechado.
   - Ao acordar às 10:20, rodou o candle das 09:00 (ciclos `42f5296a…` BTC e `0140edc9…` ETH).
   - Lacuna: 5 horas sem análise.
2. **Trabalhador de pesquisa: defeito encontrado e corrigido.**
   - A espera contava iterações de `sleep(1)`, e o tempo suspenso não contava. Por isso o ciclo das 04:02 **não rodou** até o reinício das 10:48. O processo estava vivo e sem erro.
   - Correção no commit `bb02c62`: a espera passou a usar o relógio de parede. Teste: `test_espera_usa_relogio_de_parede_e_sobrevive_a_suspensao`.
   - Lacunas que ficaram:
     - horas 03:00 a 08:00 sem ciclo próprio;
     - a previsão de 4 h do ETH para a janela 08:00–12:00 **não foi registrada**: o prazo passou com o PC suspenso, e previsão retroativa é recusada;
     - os passos atrasados (barras de 4 h das 20:00 e 00:00) foram recuperados a partir dos candles fechados.

**Conclusão de disponibilidade:** este PC **não serve como ambiente persistente** enquanto puder suspender. Ver "Decisões do proprietário".

## Reinício: checkpoint recuperado e contagem antes e depois

**Sequência:**
- parada do trabalhador às 10:48:23 UTC, nova partida às 10:48:26;
- parada da API às 10:49:02, nova partida às 10:49:05.

Contagens em `contagem_1_antes_reinicio.json` (10:47 UTC) e `contagem_2_apos_reinicio.json` (10:50 UTC).

### API da beta — idêntica antes e depois

| Registro | Antes | Depois |
|---|---|---|
| Checkpoint (último candle operado) | BTCUSDT e ETHUSDT 1797238800000 (09:00 UTC) | o mesmo |
| Reuniões / ciclos distintos | 6 / 6 | 6 / 6 |
| Reuniões repetidas (mesmo ativo, mesma hora) | 0 | 0 |
| Ordens / execuções simuladas | 0 / 0 | 0 / 0 |

**Reuniões por ativo e hora** (iguais antes e depois): BTCUSDT e ETHUSDT, uma reunião cada, às 03, 04 e 10 UTC.

O reinício não refez o candle das 09:00. O próximo ciclo é o do candle das 10:00, depois das 11:00 UTC.

### Trabalhador de pesquisa — retomou do checkpoint, sem repetir nada

**Checkpoint recuperado** (`auditoria.jsonl`: evento `inicio` com `checkpoint_carteiras: 2`):
- `tendencia/1d/BTCUSDT/[20, 50]`: patrimônio 10 000,00, último passo 2026-12-12 00:00 UTC;
- `regime/4h/ETHUSDT/200`: patrimônio 10 000,00, último passo 2026-12-13 16:00 UTC. Depois avançou para 2026-12-14 00:00, com os passos atrasados.

| Registro | Antes | Depois | O que entrou |
|---|---|---|---|
| Ciclos (fila feita) | 7 | 8 | Hora 09:00 UTC (nunca processada) |
| Horas processadas mais de uma vez | 0 | 0 | — |
| Passos de carteira de papel | 2 | 4 | ETH 4h, barras 20:00 e 00:00 (novas) |
| Previsões | 4 | 5 | #5: ETH 4h, alvo 12:00–16:00 UTC |
| Previsões repetidas (config, alvo) | 0 | 0 | — |
| Previsões liquidadas | 0 | 1 | #2: ETH 00:00–04:00, posição 0 (caixa); ETH bruto +0,127% |

**Leitura das previsões:** inconclusivo. Uma previsão liquidada, em caixa, não diz nada sobre a regra.

**Pendência:** a previsão #4 (ETH 04:00–08:00) já venceu e ainda não tem resultado. O painel só conta "vencidas sem resultado" 3 h depois do fim da janela (às 11:00 UTC, no caso dela). Se o ciclo das 11:02 não a liquidar, ela aparece como pendência no status.

**Status depois do reinício** (`status_8_apos_reinicio3.json`):
- pronto para analisar;
- último ciclo: candle das 09:00;
- próxima execução: 11:02 UTC;
- 0 erros;
- 0 duplicações.

## Demonstração anônima (`demo_anonima_rede.txt`)

Com a URL da API configurada, a demonstração sem login chama **só `/health`**.

A versão `9c61588` chamava `/api/office`, que respondia 401. Isso foi corrigido em `a36340e`. A ficha do funcionário sem login mostra "Entre com sua conta…" e não faz requisição.

## Isolamento entre contas

- **Corrigido em `93022e2`:** carteira, ordens, histórico e conversa por conta. Estado anterior: carteira global, que era o bloqueio da beta multiusuária.
- **Testes:** `tests/test_fase064_multiusuario.py`, 8 testes com tokens de teste locais, verdes localmente e no CI (run 49202593744).
- **Acesso de clientes: FECHADO** até o teste com contas reais (`PALACIO_ACESSO_CLIENTES` não definido).
- Com PostgreSQL a carteira por conta ainda não existe, e as rotas recusam contas de pessoas (falha fechada).

### O que falta para repetir com duas contas confirmadas no Supabase oficial

**Estado no projeto `oixtjkcognixmnlqncrr`, consultado só para leitura:**
- 0 usuários;
- 0 confirmados;
- 0 com papel.

**Passos, que dependem do proprietário:**
1. Criar e confirmar duas contas de teste no projeto oficial (Authentication → Users).
2. Dar papel a cada uma em `app_metadata.palacio_role`. Para testar como Cliente use `visualizador`; isso exige abrir a beta local com `PALACIO_ACESSO_CLIENTES=aberto`. Alternativa sem abrir clientes: `operador` nas duas.
3. Entrar no site local (http://127.0.0.1:5173) com cada conta, por você mesmo; eu não digito senhas.
4. Com o token de cada sessão, conferir nas rotas do backend:
   - `GET /api/auth/me`: papel e permissões vindos do servidor;
   - `GET /api/wallet`, `/api/orders`, `/api/history` e `/api/portfolio`: cada conta com a própria carteira e o próprio histórico;
   - `GET /api/agents/{id}/card`: ficha do funcionário;
   - `GET /api/wallet?conta=sistema`: precisa responder 403 para Cliente e Operador.
5. **Para as carteiras serem diferentes** em vez de só vazias e separadas: uma das contas precisa existir antes de uma decisão BUY do conselho ser replicada. Com o mercado atual (TREND SELL), isso pode demorar. Sem dinheiro real, sem ordem manual.
6. Depois disso, decidir se o acesso de clientes abre.

## Decisões do proprietário

1. **Ambiente persistente.** Este PC suspende e deixou 5 h sem análise. Escolher uma opção:
   - (a) impedir a suspensão do Windows enquanto a beta roda, com o PC ligado na tomada; ou
   - (b) autorizar um servidor (VPS). Não contrato nada sem autorização.
2. **Duas contas de teste** no Supabase oficial, com papel. Ver os passos acima.
3. **Abrir o acesso de clientes**, só depois do item 2.

### Decisão 1 tomada pelo proprietário (14/12, ~11:00 UTC): impedir a suspensão

- **Antes:** plano "Equilibrado"; suspensão após 300 s na tomada e 180 s na bateria; hibernação nunca na tomada e após 21 600 s na bateria.
- **Aplicado:** `powercfg /change standby-timeout-ac 0` (na tomada, nunca suspende). Conferido com `powercfg /query`.
- **Sem mudança na bateria:** um descarregamento total desligaria o PC. **O PC precisa ficar ligado na tomada.** No momento da mudança ele estava na bateria (49%).
- **Ainda suspende:** com a tampa fechada ou ao escolher "Suspender".
- **Para desfazer:** `powercfg /change standby-timeout-ac 5`.

### Depois da decisão (conferido às 12:50 UTC)

- PC na tomada, com 74% de bateria.
- Trabalhador: ciclos dos candles das 10:00 (às 11:02) e das 11:00 (às 12:07). Pronto, 0 erros, 0 duplicações, 10 ciclos concluídos.
- A previsão #4 (ETH 04:00–08:00) foi liquidada: posição 0 (caixa); ETH bruto +0,997%. Leitura: inconclusiva.
- API da beta: ciclos `1dfc610f607f47aa91006b8586d8c4b4` (BTCUSDT) e `4d37468a7ccb45e687a194f2bf24683a` (ETHUSDT), às 12:07 UTC.
