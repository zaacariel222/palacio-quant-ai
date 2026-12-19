# 24-X — Conferência das telas com a API (19/12/2026, somente simulação)

## Como foi conferido
- **Frontend:** código-fonte usado na VPS (`/opt/palacio-quant-ai/frontend-build/fonte`), lido por SSH sem alterar nada.
- **Backend:** API local desta branch, SQLite, um ciclo real com dados públicos da Binance, sem IA. Todas as rotas GET
  foram chamadas. O código de `api/` e `service.py` da produção (82f58e3) era igual ao da branch antes das correções da 24-X.
- **Produção:** só `/health`, `/openapi.json`, `/api/wallet` e `/api/office` sem login (200, 200, 401, 401), `/metrics`
  (404) e a página inicial do frontend (200).
- **NÃO VERIFICADO:** telas renderizadas com login e 2FA; testes `vitest` do frontend; versão publicada no Lovable;
  se a imagem em execução foi montada exatamente desta fonte.

Endereços reais: frontend `quantraderai.palaciododigital.com.br`; API `api.quant.palaciododigital.com.br`.
`quant.palaciododigital.com.br`, citado em `LOVABLE_FINAL_INTEGRATION.md`, **não resolve**.

## Rotas
Todas as rotas que o frontend chama existem na API, com o mesmo método
(`tests/test_fase24x_produto.py::test_toda_rota_chamada_pelo_frontend_existe_na_api`).
`/api/public/jobs/tick` é rota do próprio servidor do frontend (Lovable), não do backend.

## Telas (com a conta conectada)
| Tela | Chama | Situação |
|---|---|---|
| Barra superior, botão "PARAR SISTEMA" | **nada** | **Defeito grave:** só muda o navegador (D1) |
| Painel executivo | `/api/wallet`, `/api/office`, `/api/costs`, `/api/performance`, `/api/portfolio/returns` | Valores do backend. "Motor de risco" usa o estado local; "Binance: pendente" e "Ordens pendentes 0" são fixos; "Custos de IA" é o total do sistema, não da conta |
| Agentes, Monitor | `/api/office`, `/ws/events`, `/api/agents/{nome}/card` | Compatível |
| Chat | `/api/agents/{nome}/history`, `/chat` | Compatível |
| Sala de decisões | `/api/meetings?limit=20` | Compatível |
| Carteira | `/api/wallet`, `/api/history` | Compatível |
| Operações | `/api/history` | Compatível |
| Ordens | `/api/orders` | **Divergência:** a tela espera `filled`, a API envia `executada` (D6) |
| Risco | `/api/risk`, `/api/orders`, `/api/wallet`, `POST /api/risk/emergency-stop` | Compatível; limites somente leitura |
| Relatórios | `/api/decisions?limit=200` | Compatível |
| Memória | `/api/memory/{agente}` | Compatível (lista de textos) |
| Auditoria | `/api/audit` (administrador com 2FA) | Compatível; mostra `chain_ok` |
| Custos | `/api/costs`, `/api/portfolio/returns`, `/api/office`, `/api/ai/*` | Compatível |
| Notícias, Calendário | `/api/news`, `/api/macro` | Compatível; 503 se as fontes públicas estiverem desligadas |
| Inteligências | `/api/ai/config`, `PUT /api/ai/*` | Compatível (exige papel e 2FA) |
| Central do proprietário, Execução | `/api/central`, `/api/relatorio-*`, `/api/ai/*`, `/api/telegram*`, `/api/binance-testnet*` | Rotas existem; campos da Central **não conferidos um a um** |
| Simulador, Backtesting, Estratégias, Academia | cálculo no navegador | Não são resultados do backend. `/api/evaluation/{janela}` existe e nenhuma tela o chama |

Sem conta, o app mostra demonstração ou simulação local, identificada como tal; nesse modo nenhum número vem dos agentes.

## Veracidade dos dados
- No ciclo local sem IA, a API devolveu WAIT com o motivo "MAGNUS desconectado", sem inventar decisão.
- `semana_pct` e `mes_pct` são `null` sem histórico, e a tela mostra "sem histórico".
- A trilha de auditoria local conferiu (`chain_ok: true`).
- **Pontos em que a tela pode enganar:** D1, D6, D7 e D8 em `DEFEITOS_EM_PRODUCAO.md`.

## Correções propostas no frontend (não feitas: o código não está neste repositório)
1. `components/pq/AppShell.tsx`, `StopDialog`: com `backend.state === "conectado"`, trocar o conteúdo pelo componente
   `EmergencyStop` (já existe) e rotular "SISTEMA PARADO" por `backend.halted`. Não oferecer "Retomar".
2. `components/pq/BackendLedger.tsx`, `BackendOrders`: comparar `status` com `"executada"` (hoje `"filled"`).
3. `screens/overview.tsx`, `screens/system.tsx`: usar `halted || backend.halted`.
4. `screens/overview.tsx`: remover os textos fixos "Binance: pendente" e "Ordens pendentes 0".
