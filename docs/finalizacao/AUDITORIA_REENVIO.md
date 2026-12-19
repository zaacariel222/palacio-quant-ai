> **Depois da segunda passada:** A (liberar), B (trava e releitura de `aplicada`), alerta velho e exceção de `myTrades` foram corrigidos. As sondas do revisor agora encontram recusa onde antes havia venda dupla; **o revisor não releu o código dessas últimas correções**.
> Aberto: G3 parcial (ordem presa só alerta após 5 min; a parada vem na reconciliação) e o alerta que um operador pode apagar ao liberar (reaparece se a venda falhar).

# Auditoria independente do reenvio de ordens (19/12/2026, somente simulação)

## Segunda passada (depois das correções)

`X` = `src/palacio/exchange/contas_testnet.py`, `T` = `src/palacio/exchange/testnet.py`. Corretora falsa e servidor local;
nenhum código alterado. `test_final_parada.py` + `test_fase10_testnet.py`: 74 passaram, 2 pulados.

**Veredito:** não encontrei mais reenvio nem recompra **automáticos** com resultado desconhecido (G1 e G2 corrigidos).
Ainda não recomendo fechar: a liberação manual permite venda dupla mesmo com a corretora dizendo que a ordem existe
(A), e há uma corrida que corrompe o caixa (B). As duas correções são pequenas.

| Item | Veredito |
|---|---|
| G1 negócios incompletos | **Corrigido.** Parcial: nada é reenviado; executada: registrada quando os negócios aparecem |
| G2 compra desconhecida repetida | **Corrigido.** Bloqueia compras de qualquer ativo, alerta, para a conta; `retomar` recusa |
| G3 `myTrades` fora do ar | **Parcial.** Alerta só após 5 min; nada antes disso, e a conta não é parada |
| M1 liberar sem conferir | **Parcial.** Corretora toda fora: recusa. Ver (A) |
| M2 redirecionamento | **Corrigido.** 301/302/303/307/308 não são seguidos e o envio fica incerto |
| M3 trava só de processo | **Aberto**, agora com efeito demonstrado. Ver (B) |
| Resposta 200 ilegível | **Corrigido.** Vira incerta e é achada na corretora |
| Expectativa mudada em `test_fase10_testnet.py` | **Legítima.** A antiga exigia `ok` para resultado desconhecido, que é o comportamento inseguro; a nova é mais forte |

### A. Médio (alto se usado): "liberar reenvio" ignora o que a corretora mostrou (`X:474-496`, `X:450-472`)
- **R2, reproduzido:** `GET order` devolve a venda **FILLED** e `myTrades` vem vazio. `_localizar` devolve `True`, a ordem é
  liberada e sai a **segunda venda**.
- **R1, reproduzido:** `GET order` responde 503 e `myTrades` vem vazio. `_resolver` engole o erro (`X:641`), conta como
  "consultou", libera e vende duas vezes (a primeira tinha executado).
- **R3, reproduzido:** `retomar` usa `idade_min=0` (`X:792`); logo depois do timeout a ordem vira `nao_enviada` e já pode
  ser liberada, ainda dentro do `recvWindow`.
- **Correção:** liberar só se `GET order` respondeu -2013 para cada ordem, `myTrades` respondeu e a ordem tem mais de 60 s.

### B. Médio: `_cobrar_pendentes` resolve ordens sem trava (`X:498-513`, `X:674`, `X:539-551`)
- **R4, reproduzido com intercalação forçada** (barreira antes da transação) contra `reconciliar`: a venda é aplicada duas
  vezes, caixa **1059,70** contra 980,10 refeito das execuções. A conta para com "carteira não confere" e não se recupera
  sozinha. A janela real é curta.
- **Correção:** `with self.lock` em `_cobrar_pendentes` **e**, por causa da API em outro processo, ler `aplicada` dentro da
  transação (ou `UPDATE ... WHERE aplicada=0` e só aplicar se alterou uma linha).

### Menores
1. **Alerta velho (reproduzido):** quando a conciliação acha a ordem pelo laço de compras (`X:713-717`), ou quando a
   pendência de 5 min se resolve, o alerta continua enquanto houver posição. Limpar em `_registrar`.
2. O alerta pode ser apagado com a posição desprotegida, na sequência recusa, sem cotação, cotação (achado anterior,
   continua).
3. G3: a exceção de `negocios` ainda sobe de `executar` e de `reconciliar`, abortando a volta e as checagens seguintes.
4. Linhas `nao_enviada` antigas, gravadas pela versão anterior e já superadas, passam a bloquear compras e parar a conta
   na primeira conciliação (leitura do código). Conferir antes de implantar.
5. `cobrado_em` é um só para todas as ordens: com mais de uma pendente, só a mais nova é cobrada (leitura).

Frontend: o diff (texto de compra ou venda e botão) não tem defeito visível; testes e `tsc` não foram executados.

---

## Primeira passada (histórico, código anterior às correções)

Alvo: `git diff da183a2` de `finseg`, com o não commitado, e o diff de `fe-integ`. Sondas próprias com a corretora falsa,
sem rede de corretora e sem VPS. Nenhum código foi alterado.
`X` = `src/palacio/exchange/contas_testnet.py`, `T` = `src/palacio/exchange/testnet.py`.

**Veredito: NÃO APROVADO para publicar.** A regra do dono ("sem saber se executou, não reenviar e sinalizar") vale para a
venda cujo envio some por completo, mas falha em dois caminhos graves e um terceiro deixa a posição sem proteção e sem
alerta. `tests/test_final_parada.py` e `tests/test_fase10_testnet.py`: 68 passaram, 2 pulados; nenhum cobre estes casos.

## Grave

### G1. `_localizar` aceita negócios incompletos: venda dupla ou posição presa em silêncio
- **Onde:** `X:456-459`. A guarda de `X:611-613` (soma dos negócios = `executedQty`) é contornada: `_resolver` devolve
  "pendente" e, na mesma chamada, o laço registra a ordem com os negócios que houver.
- **Cenário:** venda sem resposta fica `nao_enviada`; depois a consulta da ordem responde, mas `myTrades` mostra só parte.
- **Reproduzido, parcial:** posição gerida 0,00100; vendido na corretora **0,00125** (a parte que não apareceu foi
  vendida de novo).
- **Reproduzido, executada:** metade da posição continua na carteira, ordem `executada`, sem alerta, e o stop-loss nunca
  mais é enviado (`X:301-302` devolve "aguardando" para sempre), mesmo depois de os negócios aparecerem.
- **Correção:** em `_localizar`, só registrar se a soma dos negócios daquele `orderId` for igual a `executedQty`
  (melhor: uma única função para os dois caminhos).

### G2. Compra com resultado desconhecido é repetida e não é sinalizada
- **Onde:** `X:605-607`, `X:678-682`, `X:757` (`retomar` usa `idade_min=0`), `X:305` (`nao_enviada` não é pendente).
- **Cenário:** compra executada, resposta perdida, consulta atrasada. A linha vira `nao_enviada`; a próxima decisão do
  conselho tem outro identificador e é enviada.
- **Reproduzido:** **2 compras** na corretora; a carteira fica com o dobro (0,00398 BTC, cerca de 199 USDT, acima do máximo
  de 100 por ordem). Antes da segunda: nenhum alerta, `a_conciliar` vazio, `retomar` respondeu `ok`.
- **Correção:** tratar compra `nao_enviada` como a venda: entra em `a_conciliar`, bloqueia compra do ativo e alerta até
  ser achada (também por `myTrades`) ou liberada. `retomar` não pode declarar `nao_enviada` antes de 60 s.
- A tela e o texto do alerta só falam de venda; precisam cobrir a compra.

### G3. `myTrades` fora do ar deixa a venda sem confirmação por horas, sem alerta e sem parada
- **Onde:** `X:611` (o `TestnetError` sobe), `X:377-384`, `X:676-677` e `X:723-727`.
- **Cenário:** venda de stop sem resposta; `GET order` funciona e `GET myTrades` falha.
- **Reproduzido** com a ordem envelhecida 10 h: ordem `incerta`, `protecao_falhando` vazio, conta **não** parada. A exceção
  pula a checagem de "pendente há mais de 5 min" e o problema é classificado como rede. Também aborta a volta de `vigiar`
  (os demais ativos da conta ficam sem avaliação nela) e a resolução das outras pendências.
- **Correção:** `_resolver` devolve "pendente" quando `negocios` falha; a checagem de pendência velha roda mesmo com a
  corretora indisponível; saída de proteção pendente gera alerta já na primeira volta.

## Médio

### M1. "Liberar reenvio" funciona mesmo sem conseguir consultar a corretora
- **Onde:** `X:460-461` e `X:469-475`.
- **Reproduzido:** corretora fora do ar, resposta `liberadas: [...]`, `achadas_na_corretora: False`.
- **Correção:** `_localizar` informar se as duas consultas responderam; se não, 409 "não foi possível conferir". Exigir
  também ordem com mais de 60 s.

### M2. Redirecionamento faz um pedido entregue ser classificado como "não saiu"
- **Onde:** `T:64` (`urlopen` segue 301/302/303, inclusive em POST) e `T:117`.
- **Reproduzido** com servidor local: o POST chegou, respondeu 302 para porta fechada, e o erro foi
  `URLError(ConnectionRefusedError)`. Isso viraria `rejeitada` e seria reenviado.
- O destino do redirecionamento também não passa por `checar_destino` e recebe o cabeçalho com a chave da API.
- **Correção:** abrir com um `opener` que não segue redirecionamentos (3xx vira resultado incerto).
- Sem achado nos demais casos: DNS, conexão recusada (inclusive ao proxy), reset e timeout são classificados corretamente
  (leitura do código). Risco prático baixo, pois depende de a corretora redirecionar.

### M3. API e trabalhador são processos separados; a trava é só de processo
- **Onde:** `docker-compose.yml:34-36`, `X:129`, `X:495-498`, `X:519`. Leitura do código, não reproduzido.
- `liberar`, `reconciliar` e `retomar` (API) podem correr junto com o monitor (trabalhador): `_atualizar` sobrescreve o
  status sem condição e `aplicada` é lida antes da transação (risco de aplicar a mesma ordem duas vezes na carteira).
- Só o trabalhador envia ordens, então não vi envio duplo por aqui.
- **Correção:** atualização condicionada ao status anterior e leitura de `aplicada` dentro da transação.

## Menor

1. **Alerta apagado com a posição ainda desprotegida** (reproduzido): stop recusado, uma volta sem cotação troca o texto
   por "sem cotação" e a volta seguinte apaga o alerta (`X:650-651`) durante a espera de até 2 min.
2. **Resposta 200 ilegível** (reproduzido): `resposta.get` lança exceção, a ordem fica `enviando`, sem alerta até a
   conciliação e a volta de `vigiar` é abortada. Tratar como incerta (`T:120-125`).
3. O alerta de proteção só some quando a posição sai (achado anterior, continua).

## Verificado sem defeito (sondas ou testes)

- Processo morto entre gravar e enviar, com reinício: identificador persistido, 0 reenvios, alerta e parada.
- Envio sem resposta e consultas vazias juntas: não reenvia, inclusive com "parar e liquidar" e com `CLOSE` do conselho.
- Recusa antes do envio em saída de proteção agora alerta.
- Rota `liberar-reenvio`: exige 2FA, age só na conta do próprio usuário, símbolo validado por padrão (leitura).
- Frontend: diff sem defeito visível; não executei testes nem `tsc` do frontend.

Ordem 'aberta' ou 'parcial' na corretora: bloqueia novos envios e para a conta após 5 min pela conciliação (leitura),
exceto no caso G3.

Fora do escopo desta auditoria: durante ela surgiram no worktree mudanças que não são minhas (`fixdoc.py`,
`infra/docker-compose.release.yml`, dois documentos em `docs/finalizacao/`). Não foram revisadas.
