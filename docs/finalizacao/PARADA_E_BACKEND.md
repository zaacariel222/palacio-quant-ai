# Parada de emergência e auditoria do backend (finalização)

**Produção:** commit `82f58e3`. **Branch:** `claude/finalizacao-seguranca`, **não publicada, não implantada**.
Nada foi acionado, reiniciado ou alterado em produção, e a VPS não foi consultada nesta auditoria. A coluna
"Produção" vem de rodar os mesmos testes sobre o código de `82f58e3` (`git archive`) e de ler esse código. Não é
observação do servidor em funcionamento.

Testes: `tests/test_final_parada.py` (API real com `TestClient`, instâncias separadas, CLI em processo separado,
corretora Testnet falsa, sem rede e sem IA). O cenário de dois operadores também rodou em PostgreSQL local.

## Matriz da parada

| Cenário | Produção (`82f58e3`) | Branch |
|---|---|---|
| Operador autenticado para | Grava `halt`; compras do sistema bloqueadas | Igual; a resposta diz também o que ficou de fora e se há trabalhador vivo |
| Sem login, visualizador, liquidar sem 2FA | Recusados (401/403) e nada muda | Igual |
| Parar sem liquidar, sem 2FA | Permitido, de propósito | Igual |
| Carteiras de conta e Testnet após a parada | **Continuam comprando** (D2) | Não compram (24-X) |
| "Parar e liquidar" nas contas | **Não liquida** (D3) | Liquida (24-X) |
| Banco falha durante a parada | 500, nada gravado pela metade | Igual |
| Resposta perdida e pedido repetido | Sistema: idempotente. Contas não são liquidadas | Idempotente, uma venda por posição |
| Dois operadores ao mesmo tempo | A parada simples não desfaz a liquidação, mas responde `liquidating: false` | Responde `liquidating: true` enquanto pendente |
| Confirmação pelo servidor | `{halted, liquidating}` fixos; a carteira da conta mostra `halted: false` | Valores lidos do banco, `carteiras_com_falha`, `trabalhador_ativo`, `testnet_liquidada: false`; a conta mostra `halted: true` |
| Liquidação pendente nas contas | `/api/risk` não mostra | `carteiras_liquidando` |
| O trabalhador leu? | Sem confirmação explícita. O motor relê `halt` no banco a cada ordem | Igual, mais `trabalhador_ativo` (sinal de vida, não é recibo de leitura) |
| Reinício e persistência (`halt` por outro processo) | Persiste para o sistema; contas compram (D2) | Persiste para todas |
| Stop-loss do sistema durante a parada | Funciona | Funciona |
| Stop-loss das contas durante a parada | **Não roda se o sistema não tem posição** (D4) | Roda (24-X) |
| Retomada | Só no servidor; não toca nas contas (D5) | Libera as contas e lista `carteiras_paradas` com o motivo |
| Carteira de conta ilegível | Parada responde sucesso; a exceção interrompe a proteção das contas seguintes | Contada na resposta, um evento, `monitor` em erro (`/health` degradado) |
| Trabalhador cai e a API assume a escrita | **Cópia velha das carteiras de conta: stop-loss não dispara** | Carteiras relidas na troca de dono |
| Parada do sistema entre duas contas da Testnet | A segunda conta ainda compra | Não compra |
| Parada da conta Testnet enquanto a ordem é preparada | **A ordem de compra é enviada depois da parada** | Relida imediatamente antes do envio |
| Stop-loss/liquidação Testnet após falha de rede ou recusa | **Nunca mais é reenviado** ("ordem duplicada"): posição sem proteção | Nova tentativa, no máximo uma por minuto |
| Base de uma conta Testnet ilegível | **Desliga stop-loss e reconciliação de todas as contas Testnet** | Isolada; `ilegiveis` e status de erro |

Os quatro itens em negrito das últimas linhas (carteiras relidas e Testnet) **não estavam** em
`docs/fase-24x/DEFEITOS_EM_PRODUCAO.md`. A leitura de 19/12 citada ali mostra 1 conta Testnet com automática ligada
e sem ordens: os defeitos da Testnet aparecem na primeira compra.

## Demais correções da branch

| Problema (também em produção) | Correção |
|---|---|
| Chat com IA paga aceitava operador sem 2FA | Exige 2FA; sem ele, responde só com dados |
| Estado antigo de agente aparecia como atual | `desatualizado: true` após 2 candles + 5 min; fora de "funcionais" em `/api/operations/health` |
| `ai_cost_usd` da carteira de conta é o custo do sistema inteiro | Campo `ai_cost_scope: "sistema"` (o valor não mudou) |

**Para o frontend** (campos novos, nenhum removido): `desatualizado` em `/api/agents` e `/api/office`;
`carteiras_liquidando` e `trabalhador_ativo` em `/api/risk`; `carteiras_com_falha` (número), `trabalhador_ativo` e
`testnet_liquidada` na resposta da parada; `ai_cost_scope` na carteira. A rota sem prefixo `/agents` não ganhou o
campo `desatualizado`. A saída de `python -m palacio halt|resume` passou a trazer o relato completo.

## Permissões por rota (rotas que mudam estado)

Um teste falha se surgir rota de escrita sem classificação.

| Rota | Exigência |
|---|---|
| `POST /api/risk/emergency-stop` | operador; 2FA só com liquidação |
| `POST /cycles/run`, `POST /api/simulations/backtest` | operador + 2FA |
| `PUT /api/ai/agents/{id}` | administrador + 2FA |
| `PUT /api/ai/budget`, `PUT /api/ai/prices/{m}`, `POST /api/ai/verificar` | proprietário + 2FA |
| `/api/telegram/*` (escrita) | proprietário + 2FA |
| `DELETE /api/auth/sessions/{id}`, `POST /api/auth/logout` | a própria sessão; de terceiros, administrador + 2FA |
| `POST /api/agents/{id}/chat` | qualquer conta; IA paga só operador (+ 2FA na branch) |
| `/api/binance-testnet/*` | conta pessoal; 2FA para conectar, limites, ativar, liquidar, retomar |
| Retomar o sistema | não existe rota; só `python -m palacio resume` no servidor |

Leituras que merecem decisão do dono (não alteradas): qualquer visualizador vê `/api/costs`, memória dos agentes e
reuniões do sistema; `GET /api/news` dispara consulta externa; `GET /api/wallet` cria o arquivo da carteira;
`/openapi.json` é público (D9).

## Funcionalidades do backend

"Publicada" = está em `82f58e3`. "Funcionando em produção": **NV** = não verificado nesta auditoria.

| Funcionalidade | Implementada | Testada | Publicada | Funcionando em produção | Pendência | Criticidade |
|---|---|---|---|---|---|---|
| Parada do sistema (compras) | Sim | Sim | Sim | NV (nunca ensaiada lá) | Publicar; ensaio autorizado | Alta |
| Parada alcança contas e Testnet | Branch | Sim | **Não** | **Não** (D2) | Publicar | Alta |
| Liquidação das carteiras de conta | Branch | Sim | **Não** | **Não** (D3) | Publicar | Alta |
| Liquidação da Testnet pela parada do sistema | Não | — | — | — | Decisão do dono (contrato da Fase 10: é por conta) | Média |
| Parada e liquidação por conta Testnet | Sim | Sim | Sim | Com os defeitos da matriz | Publicar correções | Alta |
| Stop-loss/alvo do sistema | Sim | Sim | Sim | NV | — | Alta |
| Stop-loss/alvo das contas | Sim | Sim | Parcial | **Falha sem posição no sistema** (D4) | Publicar | Alta |
| Stop-loss da Testnet | Sim | Sim | Sim | Falha após erro de envio ou base ilegível | Publicar | Alta |
| Retomada | Sim | Sim | Parcial | Não libera contas (D5) | Publicar | Média |
| Carteiras por conta (isolamento) | Sim | Sim | Sim | NV | Arquivo ilegível exige restauração manual | Média |
| Autenticação, papéis, 2FA, sessões | Sim | Sim | Sim | NV | Chat sem 2FA até publicar | Média |
| Custos de IA na API | Sim | Sim | Sim | NV | Rótulo de escopo não publicado | Baixa |
| Estado dos agentes | Sim | Sim | Sim | NV | Marca de dado antigo não publicada; frontend precisa exibir | Média |
| `/health` e saúde operacional | Sim | Sim | Sim | NV | `/health` público não informa parada (de propósito) | Baixa |
| Trilha de auditoria encadeada | Sim | Sim | Sim | NV | Não detecta corte do final (declarado no código) | Baixa |
| WebSocket, Telegram, relatórios, fontes, backtest | Sim | Sim (suíte existente) | Sim | NV | Fora do escopo desta auditoria | Baixa |

## Limites que continuam

- A Testnet é sempre corretora falsa nos testes; a Testnet real não foi contatada.
- Entre a última leitura de `halt` e o envio da ordem na Testnet sobra o tempo da própria chamada: uma ordem já
  enviada não é desfeita pela parada.
- Se o banco cair **depois** de gravar `halt` e antes da resposta, o operador vê erro com o sistema já parado.
  Repetir é seguro.
- Sem trabalhador vivo, a liquidação fica pendente até ele voltar.
- Uma venda protetora que a corretora recuse sempre será repetida a cada minuto e registrada, sem alerta próprio.
