# Revisão independente da finalização (19/12/2026, somente simulação)

Revisor que não implementou nada. Sem VPS, sem rede além de `git ls-remote`, sem parada real, nenhum código alterado
ou commitado.

Escopo: `claude/finalizacao-seguranca` (`4a4ceff..c470275`), `claude/integracao-parada` (`7078cd4..0f6dc3c`) e os
documentos `FRONTEND.md`, `PARADA_E_BACKEND.md` e `RECUPERACAO.md`.

## Vereditos

| Entrega | Veredito |
|---|---|
| Backend (`finalizacao-seguranca`) | **Aprovado com ressalvas.** Nenhum grave. Corrigir M1 e M2 antes de publicar, ou aceitar por escrito |
| Frontend (`integracao-parada`) | **Reprovado para publicação** até corrigir G1 |
| CI (`ci.yml`) | Seguro na leitura; **nunca executado** |
| Documentos | Aprovados com ressalvas (ver "Documentos") |

## Grave

### G1. Carteira da conta parada faz a tela dizer "SISTEMA PARADO" e desliga o botão de parada

- **Onde:** `fe-integ/src/lib/store.ts:358` (`halted: risk.halted || portfolio?.halted === true`), com efeito em
  `src/components/pq/EmergencyStop.tsx:54` (`disabled={... || halted}`), `StopDialog.tsx`, topo, celular e painel.
- **Cenário:** a carteira da conta para sozinha (perda diária, drawdown ou divergência de livro) e o sistema continua
  operando. `/api/wallet` responde `halted: true` e `/api/risk` responde `halted: false`. A tela mostra o backend parado
  e **"Parar novas operações" fica desabilitado enquanto o sistema segue comprando**.
- **Vale para:** produção `82f58e3` (`halted` da carteira é só o da conta) e a branch do backend (conta OU sistema).
- **Regressão:** antes era `risk?.halted ?? portfolio?.halted`, em que `/api/risk` prevalecia.
- **Reproduzido:** teste temporário (removido depois) com `fetchRisk → {halted:false}` e
  `fetchPortfolio → {halted:true}`: esperado `ativo`, recebido `parado`.
- **Correção:** o estado do sistema vem só de `risk.halted`; `risk` ausente vira "desconhecido". Mostrar a carteira
  parada como aviso próprio ("sua carteira está parada"), sem desabilitar a parada do sistema. Acrescentar esse teste.

## Médio

### M1. O reenvio de stop-loss/liquidação da Testnet pode vender duas vezes

- **Onde:** `src/palacio/exchange/contas_testnet.py:379-390` (`_nova_tentativa`) com `:497-506` (`_resolver`).
- **Cenário:** a corretora aceita a venda, a resposta se perde e a consulta por `origClientOrderId` ainda responde
  `-2013` depois de 60 s (consulta atrasada ou inconsistente). A ordem vira `nao_enviada`, nunca mais é consultada, e
  uma segunda venda sai com identificador novo.
- **Reproduzido** com a corretora falsa: enviadas `BUY, SELL, SELL`; a segunda venda consumiu saldo que não pertencia
  à carteira gerida (1 → 0,998 BTC), e a primeira nunca é contabilizada.
- **Limite do achado:** com a consulta respondendo certo (caso normal) há **uma só** venda, também reproduzido. Exige
  comportamento anômalo da corretora e só afeta saldo de teste.
- **Correção:** antes de criar o identificador novo, consultar de novo o anterior e os `myTrades` do ativo, ou conferir
  se o saldo do ativo ainda cobre a posição gerida; na reconciliação, reconsultar as `nao_enviada` recentes.

### M2. Recusa permanente é repetida a cada minuto para sempre, na mesma thread do stop-loss do sistema

- **Onde:** `contas_testnet.py:379-390`; `service.py`, `_monitor` (`protect()` e `vigiar_testnet` em sequência).
- **Cenário:** saldo insuficiente (Testnet reiniciada) ou filtro da corretora. Cerca de 1.440 ordens por dia por
  posição, fora o histórico de auditoria. `_nova_tentativa` faz uma consulta por tentativa anterior, a cada volta do
  monitor; `ordens(limit=200)` fica tomado por recusas. A conta não é parada nem há alerta.
- **Medido:** 301 linhas, 11 ms por volta. Extrapolação linear (não medida): da ordem de 1 s por volta após um mês,
  atrasando o stop-loss do sistema.
- **Correção:** contar as tentativas com um `SELECT COUNT(*) ... WHERE dedupe=?`, espaçamento crescente, teto e um
  evento de alerta ao atingi-lo.

### M3. A tela confirma a parada sem dizer o que ficou de fora

- **Onde:** `fe-integ/src/components/pq/EmergencyStop.tsx:25-31` e texto do diálogo (`:36-40`);
  `lib/store.ts`, `backendStop`.
- **Cenário:** com a branch do backend, `carteiras_com_falha > 0` ou `trabalhador_ativo: false` são ignorados: o aviso
  diz "liquidação das posições simuladas solicitada" sem ninguém para executá-la. Com a produção `82f58e3`, o diálogo
  promete bloquear compras e fechar posições, mas as carteiras de conta e a Testnet continuam comprando e não são
  liquidadas (D2, D3). `FRONTEND.md` §6 registra isso; a tela não avisa o operador.
- **Correção:** exibir os campos quando vierem; enquanto a produção for `82f58e3`, o texto deve dizer que a parada
  vale para a carteira do sistema.

## Menor

1. **Evento novo vira alerta falso.** `service.py:229` emite `SYSTEM_HALTED` para carteira ilegível; o frontend
   (`store.ts:373-376`) marca "parado" e alerta "operações bloqueadas". A releitura imediata corrige o estado, o
   alerta fica. Usar outro tipo, ou `scope` no payload e o frontend respeitá-lo.
2. **Releituras fora de ordem** (`store.ts:352-360`): uma leitura antiga que termina depois de uma falha mais nova
   volta a marcar o estado como fresco, por até 45 s. Guardar o início da última tentativa aplicada.
3. **`soma = 24` deixou de valer** (`painel_operacional.py:157-160`): `desatualizados` sobrepõe os demais grupos e sai
   só de `funcionais`; o comentário ainda afirma a soma.
4. `Contas.recarregar` (`contas.py`) descarta as carteiras sem fechar as conexões SQLite.
5. Liquidação das contas: se a compra de uma conta já passou pela checagem `parado()` quando o monitor encontra a
   carteira vazia e apaga `liquidate`, a posição pode sobrar após "parar e liquidar" (janela estreita, por leitura do
   código, não reproduzida).
6. **CI:** `permissions: contents: read`, sem segredos, só `push` em `claude/**` (não roda em `main` nem em PR de
   fork). Ações presas por tag, versão do bun solta. `bun install --frozen-lockfile` e `vite build` não foram
   validados; a branch não aparece no remoto, logo o workflow nunca rodou.
7. **Pacote complementar** (`RECUPERACAO.md` §4): a conferência é só `gzip -t`; um caminho ausente faz o `tar` sair
   com erro e o arquivo parcial passa. Conferir o código de saída do `ssh` e listar o conteúdo.

## Documentos (amostra)

| Afirmação | Conferência |
|---|---|
| PC: 8 dumps, 6 pacotes de contas (falta 19/12), 6 pares de pesquisa; log de 19/12 para depois do banco | Confere com `~/Palacio-backups` |
| Produção `82f58e3`: uma base Testnet ilegível desliga a vigilância de todas | Confere (`todas()` sem tratamento) |
| Produção: `/api/risk` só com `limits`, `halted`, `liquidating`; parada responde campos fixos; carteira da conta não reflete a parada do sistema | Confere no código de `82f58e3` |
| Frontend: vitest 129/129, `tsc` limpo | Confere (rodado de novo) |
| `PARADA_E_BACKEND.md` linha 34 ("nova tentativa") | **Incompleta:** não menciona M1 nem M2 |
| `FRONTEND.md` §3 (estado do sistema) e matriz da parada | **Incompleta:** não cobre G1 |
| `FRONTEND.md` §4 "Revisão independente: não feita" | Atualizar com este documento; o arquivo está **sem commit** |
| Versões publicadas (Lovable e VPS), tudo lido na VPS, ensaio de restauração com o dump real | **Não verificado** nesta revisão |

## O que foi conferido e passou

- Motor de risco, `config/` e pesquisa congelada: fora do diff (13 arquivos; nenhum em `risk/`, `config/` ou
  `research/`).
- Permissões: nenhuma afrouxada; o chat com IA paga ficou mais restrito (2FA).
- Parada não é desfeita pelos caminhos novos; a parada relida antes do envio na Testnet só bloqueia compra.
- Venda protetora com resposta perdida e consulta normal: uma só venda.
- Frontend x produção `82f58e3`: compatível sem os campos novos (ele não os consome), com as ressalvas G1 e M3.
- Testes: `test_final_parada.py`, `test_fase10_testnet.py`, `test_ensaio_restauracao.py`: 62 passaram, 2 pulados.
  A suíte completa do backend e o `vite build` **não** foram rodados nesta revisão.
