# Estado do projeto — atualizado em 14/12/2026

## Fase 12 — inteligência e operação (15/12/2026)

Implantada (API/trabalhador 84a3b80, laboratório com famílias novas, frontend). Ver
docs/fase-12/RELATORIO_EXECUTIVO.md e docs/fase-12/AUDITORIA_AGENTES_E_REDUNDANCIA.md. Suíte 263/8.

## Revisão da Fase 11 — research/fase11-reconciliacao

Integrada e implantada em 15/12/2026 (5c357c1): suíte 245/8; checkpoints preservados na VPS (1 280 lotes intactos,
só os 4 walk-forwards recalculados em 1 s, vereditos idênticos); versão do código passou a ignorar CRLF/LF.
Walk-forward contínuo começa em caixa e contabiliza trocas entre janelas.
Somente a chave das janelas inclui a versão de janelas_oos.py. O módulo estatistica.py anterior fica
preservado para manter as chaves do bootstrap e Monte Carlo. Usar laboratorio.py para avaliação atual.
Referências diárias incluem custos de entrada e usam o último fechamento UTC completo. O primeiro preço
já persistido não foi reescrito. Períodos distintos não permitem atribuir diferenças à qualidade da decisão.
Ver docs/fase-11/RELATORIO_EXECUTIVO.md.

Backend oficial na `main` (33cab58). Integração com o frontend do Lovable: branch `integration/lovable-frontend`.
**Dinheiro real: não existe caminho no código. Backend ainda não publicado na internet.**

## Fase 10 — Binance Spot Testnet por conta (14/12/2026, branch `claude/fase-10-binance-testnet`)
Somente capital de teste; host travado em `testnet.binance.vision`, sem rota de saque. Credenciais cifradas por conta,
risco por conta (limites só mais restritos), duplicidade, reconciliação, limite diário, parada por conta, 2FA.
34 testes com corretora falsa; suíte completa verde. Evidência com chave real da Testnet: **pendente do proprietário**.
Detalhes e pendências: `docs/fase-10/BINANCE_TESTNET.md`; contrato do Lovable: `docs/fase-10/CONTRATO_BINANCE_TESTNET.md`.

## Auditoria de rentabilidade (13/12/2026, branch `research/profitability-audit`)
Replay do código de produção sobre 5 anos de candles reais de 1 h (BTCUSDT e ETHUSDT), com protocolo e teste final
reservados antes dos dados. Relatórios em `docs/auditoria/`. Nenhum código de produção alterado.
- Modo padrão (sem IA): WAIT em todas as sessões; nunca opera, nunca perdeu.
- Modo regras (`PALACIO_RULES_FALLBACK=1`): 1.521 operações, bruto +135,7, taxas 1.493,2, deslizamento 746,5,
  líquido **−2.104,3 USDT**. Sem vantagem demonstrada; os custos explicam o prejuízo. Não ativar o modo regras.
- Motor de risco e stop funcionaram: maior perda individual = stop + custos (−3,15%).

## Integração com o frontend do Lovable (13/12/2026)
Teste conjunto local (frontend `b61448e` + este backend, login por servidor de autenticação de teste): agentes, eventos
ao vivo, chat, parada de emergência, reconexão e persistência funcionaram. Incompatibilidades do frontend e o prompt
para o Lovable em `LOVABLE_FINAL_INTEGRATION.md`. Novo: `SUPABASE_JWT_ISSUERS` (Lovable Cloud tem dois endereços).

## Verificado com serviço real (12/12/2026)
- Binance, dados públicos: REST (relógio, 299 candles de 1 h × 5 ativos sem lacunas, preços, livro) e WebSocket.
- API e trabalhador em processos separados: 2 reuniões com dados reais, os 24 agentes e os eventos recebidos ao vivo;
  trabalhador morto à força voltou a operar em 28 s, sem repetir reunião nem mudar a carteira (SQLite local).
- Fear & Greed, blockchain.info, BLS e Treasury responderam. CoinDesk (HTTP 429) e Cointelegraph (DNS) falharam aqui:
  ORACLE ficou sem notícias, e assim foi registrado.

## Coberto só por testes automatizados
- Stop-loss, take profit, liquidação, duplicidade, verificação independente, reconciliação, trava de escritor único.
- Login, papéis, 2FA e sessões, com chaves geradas no teste (nenhum projeto Supabase foi usado).
- IA: autorização, orçamento, modelos por agente (respostas falsas; **nenhuma chamada real, nenhum gasto**).
- PostgreSQL, Redis, Docker Compose, HTTPS/WSS local, reinício e backup: somente no CI do GitHub.

## Quem usa IA
| Tipo | Agentes |
|---|---|
| Podem usar IA (hoje desconectados) | ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS |
| Cálculo, estatística ou regras | os outros 18 |

Sem IA, ORACLE e PULSE usam regras sobre fontes públicas; os do Conselho ficam desconectados e a decisão é WAIT
(ou regras fixas, com `PALACIO_RULES_FALLBACK=1`).

## Depende do proprietário (passo a passo em `docs/IMPLANTACAO.md`)
1. Servidor e DNS para `api.quant.palaciododigital.com.br` (custo a aprovar).
2. Projeto Supabase: URL e papel `proprietario` na primeira conta.
3. Domínio do Lovable para `PALACIO_CORS_ORIGINS`, e teste com o frontend real.
4. Chave de IA, `PALACIO_AI_MAX_DAILY_USD` e autorização no painel, se quiser IA.
5. Revisar os limites de `config/risk_limits.yaml` e decidir sobre o PR para a `main`.

## Próximos passos técnicos
Dias de simulação contínua antes de julgar estratégias; cópia dos backups fora do servidor; envio dos alertas do
Prometheus (hoje só aparecem nele); filtros de lote/tick; escalar a API além de um processo exige limite de chamadas compartilhado.

## Executar
```bash
cp .env.example .env
docker compose up -d --build                         # + --profile publico (HTTPS) · --profile monitor (Prometheus)
docker compose exec worker python -m palacio validate-binance
docker compose exec worker python -m palacio halt    # parada (--liquidate fecha posições; resume retoma)
sh infra/restore.sh backups/ARQUIVO.dump             # restaura um backup
```

## Custo de IA (estimativa da versão anterior, não medida em uso real)
Entrada medida: ~3,7 mil tokens por ciclo em 4 chamadas (caracteres ÷ 4; dados de teste).
Saída suposta: 300–700 tokens por chamada. 2 ativos, candles de 1h (48 ciclos/dia), 30 dias:

| Modelo Claude | US$/mês |
|---|---|
| Haiku 5.5 | 1,40 – 2,55 |
| Sonnet 5.5 | 28 – 51 |
| Opus 5.5 | 56 – 102 |

Preços em <https://platform.claude.com/docs/en/about-claude/pricing>, consultados em 12/12/2026.
Outros provedores não foram estimados. A configuração atual mistura Haiku e Sonnet; o gasto fica limitado pelo
menor valor entre `PALACIO_AI_MAX_DAILY_USD` e o orçamento do painel. Servidor não incluído.


## Fases 06 e 06.1 — pesquisa quantitativa (13/12/2026, branch `research/fase-06`)

- **Resultado:** nenhuma estratégia aprovada.
  - Fase 06: 0 de 145 configurações passou o holdout pré-registrado de 2018–2021 (menor p de Holm 0,159).
  - Fase 06.1: todos os 14 testes de regimes e aprendizado de máquina foram rejeitados.
- **Situação do sistema:** permanece em pesquisa e simulação; motor de risco inalterado.
- **Histórico esgotado:** todo o histórico já foi consultado; só o teste prospectivo (`research/fase06/ops`, `research/fase061/forward.py`) pode confirmar algo.
- **Relatório:** `research/fase06/RELATORIO_EXECUTIVO.md`.
- **Pendências do proprietário:**
  - instalar o trabalhador na VPS e escolher as configurações em `configs.json`;
  - autorizar (ou não) a instalação de scikit-learn, XGBoost e LightGBM;
  - autorizar orçamento para o experimento de IA B/C.

## Fase 06.2 — reengenharia quantitativa (13/12/2026, branch `research/fase-06-2`)

- **Resultado:** nenhuma estratégia ou modelo aprovado.
  - 10 modelos de ML (bibliotecas reais, ambiente isolado `venv-pesquisa`) perderam para uma regra simples de tendência diária; nenhum teve calibração melhor que a taxa-base.
  - 6 famílias de fontes públicas novas: nenhuma melhora (Holm 1,0).
- **Forense:** o prejuízo do sistema de agentes se explica por:
  - exposição média de 1,7% do capital (o bruto equivale ao de comprar e manter com essa exposição);
  - custos maiores que o bruto;
  - 31% das horas em HALT por lacunas antigas na janela do SENTINEL.
- **MULTIVERSE:** é um filtro de momento de cerca de 21 dias, classificado como redundante.
- **Agentes:** classificação dos 24 em `research/fase062/results/classificacao_agentes.json` (nada removido).
- **Limitação:** não existe processo persistente para o teste prospectivo; depende da instalação na VPS.
- **Relatório:** `research/fase062/RELATORIO_FASE062.md`; ranking em `research/fase062/RANKING.md`.

## Fase 06.3 — reestruturação funcional e operação contínua (14/12/2026, branch `research/fase-06-3`)

Documentos em `docs/fase-06-3/`: relatório executivo, SENTINEL, agentes, trabalhador, guia da VPS, backup, teste prospectivo, contratos 3D, plano de integração e checklist do proprietário.

- **Preservação:** estado prospectivo exportado com manifesto e hashes (`research/fase063/preservacao.py`) e restaurado em pasta independente. O pacote está fora da pasta temporária, mas ainda **só nesta máquina**.
- **Seis agentes no backend:** fontes monitoradas (`source_checks`, estado verdadeiro, SHA-256), FOMC no MACRO, taxas no LEVIATHAN, qualidade no ATLAS. Rotas `/api/sources`, `/api/agents/{id}/card` e `/api/operations/health`. CI verde sem pulos, agora também em `research/**`.
- **SENTINEL:** classificação proporcional no site (`sentinel-integrity.ts`, 15 testes). Perde menos que a original nos 4 casos e continua negativa. **Não ativada.**
- **MULTIVERSE** redundante para direção; VOLUME e EINSTEIN sem valor demonstrado.
- **Custos:** a regra diária 20/50 corta custos para 3–7% do capital. O timing não é significativo.
- **Trabalhador 24/7:** endurecido e testado (22 testes). Compose e guia da VPS **não implantados**. Hoje roda só quando alguém o inicia neste computador.
- Nenhuma estratégia aprovada. Nada mesclado na `main`.

## Fase 06.3b — continuação (14/12/2026)

Somente simulação. `main` intacta nos dois repositórios. Nenhuma implantação externa.

- **Backup.**
  - Pacote completo mais recente: SHA-256 `30c40c1c7c51d67a76b3530871317cc097747b9d0d814e500ca14808f119158c`, íntegro e restaurado.
  - A ferramenta `preservacao.py conferir-copia` só confirma a cópia externa com o hash completo igual.
  - **Cópia externa: pendente.** Ver `docs/fase-06-3/BACKUP_VERIFICATION.md`.
- **SENTINEL proporcional em modo sombra** (site `87b9fa3` e `acf925d`):
  - a versão atual decide;
  - no replay, as decisões ficaram inalteradas nos 4 casos;
  - a proporcional liberaria 18 a 192 entradas e 0 saídas, e não bloquearia nenhuma ordem executada.

  Ver `docs/fase-06-3/SENTINEL_SHADOW.md`.
- **Regras em observação.** Registro versionado em `research/fase063/observacao/regras_em_observacao.json`. As quatro previsões estão preservadas; nenhum horizonte venceu.
- **Agentes.** Mantidos os 24. Adendo ao handoff na branch `research/handoff-063` (`ec20cc8`): os seis já funcionavam no backend, e a pendência do site é integração.
- **Docker Compose.** Testado na CI do GitHub (run `49193527494`). Os 7 testes passaram com evidência: inicialização, health check, reinício, persistência, retomada sem duplicação, backup e vigia. Ver `docs/fase-06-3/DOCKER_COMPOSE_TEST.md`.
- **Lovable.**
  - Pedido e contrato em `claude/integracao-backend-063`, no site (`a727a97`, sobre a main `c95cc1a`; 66/66 testes).
  - A falha do `world.test.ts` já foi corrigida na main do site por `85bf96a`.
- **PRs.** Sete PRs ordenados por dependência em `REPOSITORY_INTEGRATION_PLAN.md`. Caminho da beta: 1 → 2 → 3.

## Fase 06.4 — funcionalidade, beta local e carteira por conta (14/12/2026, branch `research/fase-06-4`)

Somente simulação. A `main` não foi alterada. Detalhes em `docs/fase-06-4/`.

### Trabalhador
- Relata prontidão, último ciclo, próxima execução, erros, idade dos dados e duplicações (`--status`, `--pronto`, `status.json`).
- A espera passou a usar o relógio de parede (`bb02c62`). Antes, a suspensão do PC impediu o ciclo das 04:02.

### Agentes
- Auditoria dos 24 sobre 300 candles reais, sem rede e sem IA (`AGENTS_AUDIT.md`).
- Prazos que impedem travamento: agentes 30 s, fontes 20 s, fontes em paralelo.
- Todo WAIT tem motivo gravado.

### Medição
- O relatório prospectivo compara com caixa e com comprar e manter líquido de custos, e inclui exposição e drawdown.
- Abaixo de 30 previsões por regra, a leitura é **inconclusiva**.
- Estado: 6 previsões, 2 liquidadas, ambas em caixa.

### Carteira por conta (`93022e2`)
- A carteira global foi corrigida. Cada conta tem banco, corretora simulada e motor de risco próprios, com os mesmos limites oficiais.
- **Acesso de clientes fechado** até o teste com duas contas reais. O Supabase oficial tem 0 contas.

### Frontend (`claude/integracao-backend-063`, `a36340e`)
- O clique no funcionário 3D abre a ficha do backend.
- Sem login, o frontend só chama `/health`.

### Beta local (`BETA_ENVIRONMENT.md`)
- API, trabalhador e frontend rodam neste PC.
- O PC suspendeu e deixou 5 h sem análise. A suspensão na tomada foi desativada por decisão do proprietário.
- O reinício foi conferido: checkpoint recuperado e 0 duplicações.

### CI (`CI_EVIDENCE.md`, separado da beta)
- Os runs passaram, com uma exceção: o job `docker` de `fbc1dff`, commit só de documentação, falhou no `compose up --build`.
- O mesmo código passou antes (`bb02c62`) e depois (`9dfd4cf`). Os logs exigem login, então a causa não foi confirmada; é tratada como intermitente.

### Pendente
- Duas contas confirmadas no Supabase oficial, com papel, para repetir o teste de isolamento pelas rotas.
- Decisão de abrir o acesso de clientes.
- Carteira por conta no PostgreSQL.
