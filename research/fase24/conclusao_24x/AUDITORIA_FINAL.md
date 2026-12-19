# 24-X — auditoria final independente

Auditado: `de0365a` (protocolo `c8a94c8`, anterior às implementações). Auditor não implementou nada e nada corrigiu.
Sondas: `auditar_final.py` (sem argumento: parada/contas e memória; com `modelos`: NEURAL, VOLUME e TREND). Sem rede, sem IA.

## Veredito

| Item | Veredito |
|---|---|
| Mudanças em código de produção | **Não publicar como está**: G1 é uma regressão nova; M1 a M3 deixam furos nas correções |
| Defeitos D1 a D5 | **Confirmados** no código |
| Memória | Os ataques principais foram barrados; restam dois menores |
| NEURAL V3 | Números coerentes com sementes novas; segue experimental |
| VOLUME V3 | "Reprovado" é o veredito correto |
| TREND V3 | "Resultado negativo" confirmado |
| Contribuição dos 24 agentes | **Não auditado**: o relatório não existia quando a auditoria terminou |
| Congelados | Intactos: `confere_congelado()` = True; `risk/`, `simulation/`, `config/` e módulos congelados sem diferença desde `c8a94c8` |

O motor de risco não mudou na 24-X. Os 55 testes `test_fase24x_{memoria,produto,neural,trend,volume}.py` passam;
a suíte completa não foi rodada aqui. `test_fase24x_agentes.py` (não commitado, de outro autor) não foi rodado nem avaliado.

## Grave

### G1. Uma carteira de conta com arquivo ilegível desliga o stop-loss do SISTEMA (regressão da 24-X)
`src/palacio/service.py:219-220`, `src/palacio/contas.py:57-63,110-113`.
`contas.proteger` passou a rodar **antes** da proteção do sistema. `todas()` e `snapshot()` estão fora de `try`: um `.db`
corrompido (ou que não abre) lança exceção e `protect()` sai antes de `broker.protect`. A exceção é só registrada em log,
tanto na vigilância quanto em `run_once`, e se repete a cada volta. Antes da 24-X o sistema era protegido primeiro.
Reproduzido (P1): com um arquivo inválido na pasta, o preço cai 50% e a posição do sistema continua aberta.
**Correção:** isolar (`try/except` em volta de `self.contas.proteger` e, em `todas()`, por arquivo, com alerta), ou chamar
as contas depois de `broker.protect` e também no retorno antecipado. Acrescentar o teste.

## Médio

### M1. `resume` libera carteira de conta parada por livro divergente
`src/palacio/contas.py:104-108`, `src/palacio/service.py:511-512`.
`SimulatedBroker.reload` para a carteira quando caixa ou posições não conferem com as execuções. `retomar` apaga `halt`
de todas sem chamar `reconcile()`; no trabalhador, que já tem a conta aberta, a parada não é reposta. Reproduzido (P2):
caixa adulterado, parada, `resume`, conta liberada e ainda divergente. A retomada do sistema e a da Testnet reconciliam.
**Correção:** `reload()`/`reconcile()` por conta; manter parada a que divergir e informar no retorno do comando.

### M2. Parada acionada durante a recotação não impede a compra na conta
`src/palacio/service.py:259-262`. O `halt` é lido **antes** de `_requote` (rede, segundos). Parada nesse intervalo: a compra
é replicada nas contas e na Testnet. Com "liquidar", a vigilância vê a conta ainda vazia, apaga o pedido
(`contas.py:114-117`) e a posição criada depois fica aberta. Reproduzido (P3). Janela estreita, mas é o caso da emergência.
**Correção:** reler `halt` depois da recotação e, melhor, gravar `halt` em cada carteira de conta na parada do sistema
(o motor de risco de cada uma passa a recusar).

### M3. Falha numa conta interrompe parada e retomada das demais
`src/palacio/contas.py:99-108`. Sem isolamento por conta: um erro de gravação (ou um `.db` ilegível em `todas()`) deixa as
contas seguintes sem pedido de liquidação, e a API responde erro com o sistema já parado. Reproduzido (P4).
**Correção:** `try/except` por conta, continuar e devolver a lista das que falharam.

## Menor

1. **Revisor "independente" contornável** — `diario.py:146`. `"auditor\u200b"` conta como revisor diferente de `"auditor"` (sonda M4).
   Nome livre não é identidade; normalizar (NFKC, remover caracteres de formato) ou declarar o limite.
2. **Reprovação datada antes da aprovação não revoga** — `diario.py:124-130` escolhe pela data, não pela ordem de inserção
   (sonda M6). Coerente se a data for verdadeira; recusar na gravação datas anteriores à última validação, ou fazer a
   reprovação prevalecer. `memoria.py` está congelado, então a regra teria de ficar no diário.
3. **Candidatos sem prova de pré-registro.** Os três candidatos de NEURAL e de VOLUME só aparecem no mesmo commit dos
   resultados. `c8a94c8` fixa metas e sementes, não os candidatos. O "escritos antes de rodar" não é verificável.
4. **`RECUPERACAO_DE_DESASTRES.md` §A** manda rodar `infra/restore.sh`, que usa `docker compose` sem os quatro `-f`
   (`restore.sh:7-9`), o mesmo problema que o defeito O5 aponta no plano antigo. Não ensaiado.
5. **`DEFEITOS_EM_PRODUCAO.md`** pode acrescentar que "corrigido" em D2 e D3 ainda tem M2 e M3.

## Defeitos alegados

| # | Versão instalada (`82f58e3`) | Branch |
|---|---|---|
| D1 botão do topo | **Confirmado** no fonte local do frontend (`feint`, `feint-ilha`): `StopDialog` só chama `setHalted`; `backendStop` existe e não é usado ali. A cópia da VPS não foi lida por mim | não corrigido |
| D2 parada não impede compra em contas e Testnet | **Confirmado**: `_replicar` não lê `halt`, e a decisão continua BUY mesmo recusada na carteira do sistema | corrigido, com M2 |
| D3 liquidar não alcança contas | **Confirmado** | corrigido, com M2 e M3 |
| D4 stop das contas sem posição no sistema | **Confirmado**: `return []` antes de `contas.proteger` | corrigido, com G1 |
| D5 HALT permanente nas contas | **Confirmado**: `resume` não toca nas contas | corrigido, com M1 |
| D6 tela Ordens | **Confirmado** no fonte: `BackendLedger.tsx:34` compara `filled` | não corrigido |

D7 a D10 e O1, O2, O4, O6, O7 dependem de telas, VPS ou provedor: **não verificados** aqui.
Comandos e rotas dos manuais conferidos e existentes: `palacio halt [--liquidate]`, `resume`, `healthcheck`,
`backup_contas restaurar`, `backup.sh once`, `/api/risk/emergency-stop`, `/api/binance-testnet/{parada-emergencia,retomar,ordens,execucoes}`.
Nada foi executado na VPS. `puxar_backups.ps1` (remoção de CR): correto por leitura; não executado.

## Memória

Barrados: lição retrodatada publicada direto após invalidação (sonda M1), lição nova herdando validação (sonda M2), validação futura
(sonda M5). Restam os menores 1 e 2. Os limites da camada congelada (`memoria.py`) e a publicação retrodatada sobre erro
validado sem lição já estão declarados em `AUDITORIA_MEMORIA.md`; não os recontei. Sem consumidor em produção.

## Modelos (variações não vistas)

**NEURAL V3**, 2000 séries por célula, sementes 7000000+ (alegação de vantagem):

| Família | 300 | 1000 |
|---|---|---|
| GARCH persistente | 2,15% | 0,25% |
| GARCH com caudas t4 | 0,55% | 0% |
| salto de volatilidade 4x | 3,60% | 3,25% |
| volatilidade em blocos | 2,60% | 3,10% |
| AR +0,2 | 79,05% | 99,45% |
| AR -0,2 | 87,65% | 100% |

Nulas novas abaixo de 5%; a detecção de 79% em 300 se repete (meta de 80% de fato não atingida). AR negativo também é
"vantagem": numa carteira só compra isso não se traduz em ganho (o relatório já avisa). M1 (efeito extinto, 40%) segue aberto.

**VOLUME V3**, 300 injeções novas por ativo, só confirmação: caso principal 258/300 (BTC) e 277/300 (ETH), coerente com
88,5%. Com devolução de 60 a 74%: 19 e 30 de 300. Com volume 3,9x: 128 e 143. A detecção é dos limiares escolhidos, como o
relatório admite. A reprovação em rompimentos legítimos permanece.

**TREND V3**: os 24 líquidos por par e os 3 da carteira se reproduzem de `dados24u`. Controle alternativo (blocos de 28 dias
embaralhados, 500, mesma exposição): nenhuma hipótese supera o p95 em par algum. O resultado negativo não depende do
controle circular.

## Antes de fechar

G1 é obrigatório antes de qualquer publicação; M1 a M3 são pequenos e devem ir junto. Depois de corrigir, rodar a suíte
completa e conferir o CI. O relatório dos 24 agentes continua sem revisão independente.

---

## Segunda rodada: correções (`db85695`) e contribuição dos 24 agentes

### Correções G1 e M1 a M3: resolvidas nos cenários reportados

`auditar_final.py`: P1 a P4 agora passam. `test_fase24x_produto.py` e `test_fase24x_agentes.py`: 11 passam. A suíte
completa não foi rodada aqui. Restos, todos **menores** (por leitura do código, não reproduzidos):

1. Carteira ilegível é pulada em silêncio (`contas.py:61-64`): a parada, a liquidação e o `resume` respondem sucesso sem
   citá-la; só há log, repetido a cada volta da vigilância, sem evento para o dono.
2. `retomar` mantém parada a carteira divergente, mas o comando ainda informa `halted: false` sem listar quais ficaram.
3. Na Testnet o `halt` é relido uma vez antes de `testnet.replicar` (`service.py`), não entre as contas; lá há rede
   (cotação e ordens) entre a leitura e o envio. Nas carteiras simuladas a janela restante é desprezível.

### Contribuição dos 24 agentes: a tabela de medições serve, parte das classes não

Confirmado no código: os analistas são idênticos em `82f58e3` e na branch; na produção só travam por código o portão do
TREND, a objeção do SENTINEL, o `status` do CHALLENGER e o sinal do MAGNUS. A coluna `classe` do JSON bate com a tabela.
"Nenhuma contribuição comprovada" se sustenta.

**Médio**

- **A1. TREND "negativa" não se sustenta.** Retirar TREND, CHALLENGER ou MAGNUS dá números **idênticos** (649 decisões,
  +1,94 pp; 537 e +1,89 pp na produção simulada), porque os três apenas impedem toda compra. O relatório diz que isso
  "mede dependência estrutural, não valor" para CHALLENGER e MAGNUS, que ficam "operacional", e usa a mesma medida para
  chamar o TREND de "negativo". Não há controle de entradas aleatórias. Além disso, a tabela omite que retirar só a
  objeção SMA100 do TREND **piora** o período longo em 1,39 pp (−7,41% → −8,80%, `RESULTADO_AGENTES.json`,
  `TREND_SEM_OBJECAO`). Classe sugerida: desconhecida (ou operacional), registrando que a regra de entrada perdeu dinheiro.
- **A2. Critério de "operacional" x "redundância" não é uniforme.** EXECUTOR e AUDITOR têm 0 diferenças e a própria
  evidência diz que quem executa é o broker e quem guarda a trilha é o Store: pela régua usada em GUARDIAN e CAPITAL,
  seriam redundantes, ou então a classe "operacional" precisa de definição (função de registro, não de decisão). VOLUME
  é "operacional" por efeito só no modo de regras, desligado na produção. A classificação não define as cinco classes.
- **A3. SHIELD "redundância" sem teste que o exercite.** A queda injetada (`ablacao_agentes.py:235-252`) parte de carteira
  **sem posição**; o SHIELD só tem conteúdo com posição (`analysts.py`, `shield`). Os 60/60 vetos vêm da compra bloqueada
  pelo motor de risco e não dizem nada sobre ele. Para a IA, o efeito não foi medido: "desconhecida" é o correto.

**Menor**

- ATLAS "operacional" se apoia em dossiê e `mudanca_de_regime`, que a ablação desliga (`p._aprendizado` vazio): é leitura
  de código, não medição.
- `test_fase24x_agentes.py` só confere que há 24 entradas com texto; a regra para "comprovada" nunca é exercida.
- A classificação é escrita à mão no JSON; o script não a gera nem a confere.
- O controle aleatório do VOLUME não terminou (declarado).

**Reprodução por amostra** (1 processo, após a última edição do script): `falhas()` dá os mesmos 9 números do JSON, com
60 casos. Numa semana (336 ciclos, produção simulada, sem os 3 cálculos caros), TREND, CHALLENGER e MAGNUS retirados dão
o mesmo efeito entre si (79 decisões, +0,51 pp), e AUDITOR e EXECUTOR, nenhuma diferença. A ablação inteira não foi
reexecutada: uma tentativa parcial estourou o tempo sem gerar saída. `main()` e os totais do JSON seguem não reproduzidos.
