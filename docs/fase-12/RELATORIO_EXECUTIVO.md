# Fase 12 — relatório executivo (15/12/2026, ~01:45 UTC)

Branch backend `claude/correcoes-beta-064` (84a3b80 + docs) · frontend `claude/fase-07-carteira-unica`.
Nada foi para a `main`. Dinheiro real: inexistente no código. Gasto com IA: US$ 0. Nenhum serviço contratado.

## 1. Funcionalidades concluídas (com evidência)

| Prioridade | Entrega | Evidência |
|---|---|---|
| P1 IA | `GET /api/ai/admin` (provedores, travas, consumo do dia e do mês, falhas, latência média/p95 e custo **por agente**, alertas); `POST /api/ai/verificar` testa chave e rede pela lista de modelos (**gratuita**, não chama o modelo; sem chave nem acessa a rede); teto mensal no painel (padrão **US$ 20**, nunca acima do servidor) com bloqueio automático; chamadas com esforço baixo; recusa/corte do modelo registrado com o custo e nunca vira decisão | `tests/test_fase12.py` (6) e `test_access.py::test_fase12_admin_da_ia_por_papel`; em produção a rota recusa papel operador (403) |
| P2 agentes | auditoria medida em 24 reuniões reais e investigação de redundância | `docs/fase-12/AUDITORIA_AGENTES_E_REDUNDANCIA.md` |
| P2 processamento | cada reunião registra esperados/recebidos/analisados/descartados/pendentes (24 esperados) | produção: 24 recebidos, 20 analisados, 4 descartados (os 4 de IA), 0 pendentes |
| P3 conselho | dossiê de cada decisão: contexto, evidências a favor e contra, qualidade, risco, custos estimados, exposição, motivo, contribuição de cada agente; **resultado posterior** juntado na leitura (a trilha continua imutável) | `GET /api/decisions/{id}/dossie` → 200 em produção; reuniões a partir de 02:00 gravam o dossiê na própria reunião |
| P4 memória | `/api/aprendizado`: acerto e deterioração por agente, erros recorrentes, oportunidades perdidas, fontes desatualizadas, mudança de regime; tudo limitado ao instante da decisão; resumo entregue ao conselho em toda reunião | 3 testes (incl. “previsão que vence no futuro não conta”); produção: 24 reuniões, 0 previsões resolvidas ainda, 4 fontes desatualizadas (os 4 de IA), regime “amostra insuficiente” (12 de 96 pontos) |
| P5 Testnet | painel por conta em **Integrações**: faixa de teste, chave e segredo só enviados (campos de senha, limpos após o envio, nada no navegador), 2FA, saldo virtual, posições, histórico de ordens, reconciliação, parada de emergência, retomada, execução automática | teste de frontend `central-testnet.test.tsx`; backend da Fase 10 (cifra AES-GCM, sem saque, dedupe, recuperação, perda diária) já em produção |
| P6 laboratório | novas famílias em módulo com versão própria: momentum 90, reversão 20, rompimento 20/10, regime 200, SMA 10/30 com dimensionamento por volatilidade (família A) e vizinhas da SMA 10/30 — 8/24, 12/36, 10/40 (família B, robustez); Holm por família pré-declarada | **checkpoints preservados**: versão do código continua `46cff7727e1b`, 1 280 lotes da Fase 11 reaproveitados, só os 64 experimentos novos rodam (≈ 640 000 simulações, ~2 s/lote, CPU 0,5) |
| P7 campeonato | SMA 10/30 em sombra (BTC/ETH e ETH/SOL), métricas (resultado do dia e acumulado, acerto, profit factor, expectativa, Sharpe, Sortino, dias abaixo do pico) e ranking em JSON; histórico, prospectivo e Testnet separados no relatório | `test_fase12_sma1030_em_sombra_e_metricas`; ranking de 15/12 gravado |
| P8 central | `GET /api/central` (administrador): saúde dos agentes, VPS (carga, memória, disco), Testnet, IA, laboratório, ranking, últimas operações e decisões, resultado líquido, backups, disponibilidade e alertas; tela na **Central do proprietário** | `test_fase12_central_do_proprietario` e `..._le_o_monitor`; em produção a API lê laboratório, carteiras e monitor (somente leitura) |
| P9 autonomia | o monitor (a cada 5 min, Telegram quando configurado) passou a vigiar o laboratório e a idade dos backups e grava um estado para a Central sem abrir a pasta de backups (continua só do root) | `/var/lib/palacio-monitor/estado.json`: banco 11 h, contas 7 h, sem problemas |
| P10 aceitação | ver seção 4 | 263 aprovados / 8 pulados |

## 2. Agentes efetivamente operacionais

**20 de 24.** Os 16 analistas, ORACLE e PULSE (regras), EXECUTOR e AUDITOR contribuíram em 24/24 reuniões.
SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS estão **prontos e bloqueados** por falta da chave Anthropic:
toda decisão é WAIT. Só o TREND emite sinal direcional; CAPITAL, SHIELD, SENTINEL e GUARDIAN ficaram
constantes porque a carteira nunca operou. Nenhum agente removido (redundância só parcial; ver auditoria).

## 3. Resultados financeiros líquidos (sem invenção)

- **Sistema oficial**: 10 000,00 (0,00%) — nenhuma operação; custo de IA US$ 0.
- **Campeonato prospectivo** (desde 14/12, em sombra): regras sem IA, SMA 20/50, SMA 10/30 (as duas), adaptativa
  e caixa em 10 000,00 (0,00%, todas fora do mercado); comprar e manter −2,41% (100%) e −0,24% (5% por ativo).
  Um dia: **nenhuma diferença é estatisticamente significativa**.
- **Histórico** (laboratório 2017–2026, custos 0,15%/lado): a SMA 10/30 é candidata em ETH e SOL; no walk-forward
  corrigido só ETH superou o comprar e manter fora da amostra (+1 807% vs +1 238%). BTC, SOL e BNB perderam
  para o comprar e manter. **Nenhuma vantagem estatística após custos foi demonstrada de forma prospectiva.**
- **Testnet**: nenhuma ordem (falta a chave HMAC).

## 4. Testes

- Backend: **263 aprovados, 8 pulados** (PostgreSQL/Redis reais, só no CI). Nenhum reprovado.
- Frontend: tsc limpo; vitest **97/97**.
- Aceitação por categoria (pytest -k): isolamento entre usuários 26; falha de conexão/indisponibilidade da
  Binance 12; indisponibilidade da IA e orçamento 7; dados incompletos 6; ordens duplicadas 6; recuperação e
  reinício 10; autenticação e permissões 22; reconciliação 3 — todos aprovados.
- Em produção: API e trabalhador saudáveis após reinício às 01:3x; laboratório reiniciado retomou sem
  refazer lotes; rotas novas respondem com os papéis certos (dossiê e aprendizado 200; central e IA 403 para
  operador).
- Não testado em produção: queda real de internet da VPS e reinício da VPS inteira (só em teste isolado).

## 5. Custos

IA US$ 0 (chave ausente). Infraestrutura: só a VPS já contratada. Fontes de dados: públicas e gratuitas.
Estimativa com a chave: ~25% das reuniões têm evento relevante (6 de 24) → ~12 reuniões/dia × 4 conselheiros
≈ **US$ 0,50–0,60/dia (~US$ 16/mês)**, dentro dos US$ 20. Estimativa, não medição: a primeira semana com a
chave dirá o valor real; o bloqueio mensal e diário impede passar do teto.

## 6. Pendências técnicas

1. Previsão verificável para os agentes além do TREND (hoje só ele tem acerto mensurável).
2. Ablação dos agentes e comparação “com IA × sem IA” exigem semanas de reuniões e a IA ligada.
3. Liquidez e correlação ainda não viraram famílias no laboratório (o retrato congelado só tem fechamentos).
4. A imagem do frontend dcf098f não foi guardada (etiqueta errada); a 06cb0fb foi guardada antes do último envio.

## 7. Intervenções que dependem só do proprietário

1. **IA**: colocar `ANTHROPIC_API_KEY` e `PALACIO_AI_MAX_DAILY_USD=0.66` em `/opt/palacio-quant-ai/.env`
   (o mensal já está em 20), reiniciar a API e o trabalhador e autorizar as chamadas pagas no `/painel`.
   Antes, `POST /api/ai/verificar` confirma a chave sem gastar.
2. **Papel administrativo**: sua conta no backend é `operador` e sem 2FA nesta sessão; a Central e a IA
   exigem `palacio_role` = `proprietario` no Supabase e login com 2FA.
3. **Testnet**: criar a chave HMAC em testnet.binance.vision e conectá-la em Integrações (com 2FA) ou com
   `/root/palacio-testnet-producao.sh conectar`. Depois disso faço a validação de compra e venda.
4. **Telegram**: criar o bot e gravar `/root/palacio-alertas.env`.
5. Abrir os PRs e decidir o merge.

## 8. Critérios objetivos para considerar o sistema pronto

1. 24/24 agentes contribuindo por 7 dias seguidos, sem falha não explicada.
2. ≥ 30 previsões resolvidas por agente com sinal, com acerto e deterioração publicados.
3. Testnet: ≥ 20 ordens automáticas (compra e venda) com reconciliação sem divergência e uma parada de
   emergência exercitada.
4. ≥ 30 dias de campeonato prospectivo com custos completos e custo de IA medido.
5. Vantagem após custos **confirmada fora da amostra e no prospectivo** (Holm < 0,05 e intervalo do bootstrap
   acima de zero) — hoje **não atendido**.
6. 7 dias sem intervenção manual, com backups diários verificados e alertas funcionando.
