# Finalização do frontend (19/12/2026)

Branch `claude/integracao-parada` (commit `0f6dc3c`), criada de `origin/main`. **Sem push, merge, deploy ou login.** Nada foi alterado no Lovable.

## 1. Versão publicada

Conferida por GET do HTML e dos 80 arquivos JS públicos de cada endereço, procurando textos próprios de cada commit. É uma inferência por conteúdo: o build não informa o commit.

| Endereço | Versão no ar | Indícios |
|---|---|---|
| `palacio-quant-ai.lovable.app` | `main`, até `be4afcf` (Fase 12.2 + papéis + restrição de relatórios) | tem "relatórios de pesquisa" restritos e tetos do servidor; não tem notícias, Testnet completa, ilha nem Central de Rentabilidade |
| `quantraderai.palaciododigital.com.br` (VPS) | ilha, até `b6d9d48` (Fase 24) | tem Central de Rentabilidade, ilha, notícias, relatório da manhã; não tem a restrição de `be4afcf` na tela |
| `quant.palaciododigital.com.br` | não resolve (DNS) | — |

**Nenhum dos dois tem a correção do botão de parada** (`8182e11`) nem esta branch. O defeito D1 continua no ar nos dois.

## 2. Divergência e integração

- Base comum: `b719f45`.
- `main` tem 1 commit a mais, `be4afcf` (bot do Lovable): restringe relatórios de pesquisa a operador ou acima (tela, serviço, teste e migração `0004`).
- A ilha tem 9 a mais (Fases 15 a 24): Testnet, Telegram, notícias e calendário, relatório da manhã, estados dos agentes, ambiente 3D, Central de Rentabilidade e a correção do caminho `/api/binance-testnet`.

Escolha: **merge** (`--no-ff`) de `claude/fix-botao-parar` sobre `origin/main` (`7078cd4`). O botão corrigido usa componentes e estado que evoluíram na ilha, então escolher commits isolados traria dependências pela metade; o merge também preserva `be4afcf` e não reescreve histórico (regra do Lovable no `AGENTS.md`). Não houve conflito (`src/screens/cloud.tsx` foi combinado automaticamente).

Atenção: levar isto à `main` publica **as Fases 15 a 24 inteiras** no projeto do Lovable, não só a correção. É decisão do fundador.

## 3. O que foi corrigido

| Problema | Correção |
|---|---|
| "Motor ativo" vinha da trava local (D7) | Painel, Risco, telão 3D e Configurações dizem de quem é o estado: backend ou simulador |
| `halted` e carteira antigos continuavam como atuais após queda | Releitura de `/api/risk` e `/api/wallet` a cada 20 s; leitura vale 45 s; falha ou queda vira "desconhecido", com "última leitura às ..." |
| Retomada feita no servidor nunca chegava à tela | Coberta pela mesma releitura |
| Evento antigo reproduzido podia marcar "parado" | Só evento ao vivo muda o estado; o reproduzido só provoca releitura |
| Parada considerada feita por qualquer resposta 2xx | Exige `halted: true`; falha de comunicação diz "NÃO foi confirmada" |
| Celular sem distinção | Selo no topo: "Backend ativo/parado/?" ou "Simulador/Sim. parado"; botão "PARAR" (backend) ou "PARAR SIM." (conferido em 375 px) |
| Ordens "Executadas" vazia (D6) | Aceita `executada` (backend) e `filled` |
| Textos fixos (D8) | "Binance: pendente", "Ordens pendentes 0", "Simulador Operacional", "Testnet Pendente" e a lista de integrações pendentes corrigidos; custo de IA rotulado como do sistema inteiro |
| Simulador com conta conectada oferecia Comprar/Vender que sempre falhavam | Botões desativados com explicação |
| Ciclo automático ligável com conta (sem efeito) | Desativado com explicação |
| Lista de agentes sem aviso de dado velho | Aviso de "última leitura" |

## 4. Verificação

| Item | Resultado |
|---|---|
| vitest | 129 de 129 (16 arquivos) |
| `tsc --noEmit` | sem erros |
| `vite build` | concluído |
| Visual | painel em 375 px, com estados do backend **injetados no navegador** (sem conta nem backend real). Computador e demais telas não foram conferidos visualmente |
| CI Linux | workflow criado em `.github/workflows/ci.yml`; **ainda não executado** (sem push). `bun` não existe nesta máquina: `bun install --frozen-lockfile` não foi validado |
| `eslint` | não executado |
| Revisão independente | **não feita**; quem implementou não a substitui |

Parada de emergência em ambiente isolado (testes do frontend, servidor falso):

| Cenário | Situação |
|---|---|
| Operador autenticado confirma | testado |
| Usuário sem permissão | a recusa do servidor é testada; o botão desativado por papel segue `commandState` (testado em `services`), sem teste de tela |
| Backend indisponível / falha durante a parada | testado |
| Dois operadores | duas chamadas simultâneas no mesmo navegador; concorrência real é do backend |
| Reinicialização e persistência | ao reconectar, lê "parado" do servidor (testado); a persistência em si é do backend |
| Confirmação pelo servidor | testado |
| Stop-loss | **não testável no frontend** |

## 5. Funcionalidades por tela

"Publicada": L = Lovable, V = VPS, na versão anterior às correções. "Testada" refere-se a teste automático. **Nenhuma linha foi verificada funcionando em produção com login.** "Auditada" = leitura do código por quem implementou; "parcial" = só trechos.

| Funcionalidade | Implementada | Testada | Auditada | Publicada | Pendência | Criticidade |
|---|---|---|---|---|---|---|
| Parada do topo | sim | sim | sim | antiga, com defeito (L, V) | publicar; ver nota abaixo | **Crítica** |
| Parada em Risco (backend) | sim | parcial | sim | L, V | publicar estado "desconhecido" | Alta |
| Parada da Testnet | sim | parcial | sim | V | sem diálogo de confirmação | Média |
| Barra superior | sim | parcial (visual) | sim | L, V | conferir computador | Alta |
| Painel executivo | sim | parcial | sim | L, V | ver lista abaixo | Média |
| Ordens / Operações | sim | sim / parcial | sim | L, V | publicar D6; lista mantém linhas antigas quando há erro (com aviso, sem horário) | Média |
| Carteira (backend) | sim | sim | parcial | L, V | conferir com login | Média |
| Carteira Testnet | sim | parcial | parcial | V | conferir com login | Média |
| Simulador local | sim | parcial | sim | L, V | — | Baixa |
| Risco e limites | sim | parcial | sim | L, V | limites locais valem só para o simulador | Baixa |
| Alertas | sim | não | sim | L, V | só da sessão; não persistem | Média |
| Sala de decisões / Reuniões | sim | parcial | parcial | L, V | conferir com login | Baixa |
| Agentes / Monitor | sim | sim | sim | L (Monitor), V | ficha e telas 3D usam a última lista após queda | Baixa |
| Inteligências e orçamento | sim | parcial | sim | L, V | não testado com 2FA real | Média |
| Central do proprietário | sim | sim | parcial | L (sem rentabilidade), V | conferir com login | Média |
| Integrações | sim | parcial | sim | L, V | — | Baixa |
| Configurações | sim | não | sim | L, V | — | Baixa |
| Notícias / Calendário | sim | não | sim | V | não existe no Lovable | Baixa |
| Telegram | sim | parcial | sim | V | não existe no Lovable | Baixa |
| Relatórios / Auditoria / Memória / Custos | sim | sim (exceto Custos) | sim | L, V | IA é do sistema, não da conta | Média |
| Mercado / Estratégias / Backtest / Academia | sim | parcial (cálculo) | parcial | L, V | locais; não usam o backend | Baixa |
| Login, 2FA, papéis, sessões | sim | parcial | parcial | L, V | **nunca conferido com conta real nesta rodada** | Alta |
| Escritório 3D | sim | parcial (lógica) | parcial | L, V (ilha só V) | modelos `/__l5e/...` dão 404 em execução local (esperado fora da hospedagem) | Baixa |

## 6. Pendências que não foram corrigidas

1. **A parada do botão depende do backend.** Na produção instalada (`82f58e3`), a parada do sistema não impede compra nas carteiras de conta nem na Testnet (D2). Publicar só o frontend faz o botão parar o sistema, **não** as contas. A Testnet tem parada própria, na tela da conta.
2. Painel executivo com conta: o resultado semanal e mensal aparecem como "não informado", embora `/api/portfolio/returns` os entregue (já exibidos no painel de curva, na mesma tela).
3. Painel executivo com conta no ambiente "Demonstração": mostra valores do backend sob a etiqueta de demonstração.
4. Custo de IA por conta não existe na API (D8): foi apenas rotulado.
5. Telão 3D de notícias diz "nenhuma fonte conectada" mesmo com o backend; agentes como ORACLE aparecem "integração pendente" no modo local.
6. `FRONTEND_STATUS.md` está desatualizado.
7. Não foi verificado se o build do Lovable está configurado com o endereço da API.

## 7. Para publicar (só com autorização)

1. Push da branch e CI verde.
2. Revisão independente.
3. Decidir se a `main` recebe as Fases 15 a 24.
4. Publicar no Lovable e remontar o frontend da VPS separadamente; guardar a imagem anterior para retorno.
5. Conferir com conta real: papel, 2FA, parada **em ambiente de teste**, ordens e carteira.
