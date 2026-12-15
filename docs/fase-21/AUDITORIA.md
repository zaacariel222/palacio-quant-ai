# Fase 21: auditoria final (primeira passagem)

A auditoria foi feita em 15/12/2026, entre 16:20 e 16:45 UTC, em modo somente leitura.

Foram examinados:

- o servidor em produção, rodando o commit `76d4f3f` do backend;
- o frontend da VPS, no commit `193876e` da Fase 20;
- o build publicado pela Lovable no domínio oficial.

Nenhum ciclo foi interrompido e nenhum limite, credencial ou estratégia foi alterado. Identificadores de conta, endereços e chaves foram omitidos deste documento.

## Resumo

| Área | Situação | Evidência |
|---|---|---|
| Worker contínuo | **OK** | 27 horas seguidas com 2 decisões por hora (BTC e ETH), sem lacuna, de 14/12 14h a 15/12 16h UTC |
| Motor de risco independente | **OK** | Limites em `config/risk_limits.yaml` (perda diária 3%, 10% por ativo, drawdown 10%, 3 perdas seguidas). Os agentes não têm ferramenta para alterá-los |
| Limites da Testnet | **OK** | Em código: `PADRAO = {capital_usdt: 1000, max_ordem_usdt: 100}`. Limites por conta só podem ser iguais ou mais restritos |
| Dinheiro real e saque | **Bloqueados** | O host é fixo em `testnet.binance.vision`. Rotas de saque, transferência, margem e `/sapi` são recusadas antes do envio. `/health` retorna `real_money: false` |
| Ordens duplicadas | **OK (testado)** | A segunda ordem idêntica foi recusada com "ordem duplicada" nas duas validações técnicas de 15/12 |
| Parada de emergência | **OK (testada)** | Com a conta parada, as ordens seguintes foram recusadas ("conta parada"); depois houve a retomada. Tudo está registrado na trilha |
| Circuit breaker | Implementado, **não exercitado** | Regra de 3 perdas seguidas e limite diário em `risk/engine.py` e `contas_testnet.py`. Ainda não houve operação real que o acionasse |
| Trilha de auditoria | **OK** | Eventos encadeados por hash (`prev` → `hash`) |
| Reconciliação da Testnet | **OK** | A última reconciliação, às 16:28, não encontrou problemas. O resíduo de BTC abaixo do mínimo negociável é retirado da posição gerida (critério conservador) |
| Autenticação | **OK** | Carteira, central, portfólio, ordens, risco, auditoria, reuniões, eventos do escritório, Telegram, agentes e saúde do sistema respondem 401 sem login. A API expõe só a porta local. `/metrics` responde apenas na rede interna e dá 404 por fora. Portas públicas: 22, 80 e 443 |
| Isolamento de contas | **OK** | Há um banco próprio por conta, tanto na simulação quanto na Testnet |
| Telegram | **OK** | Só comandos de consulta. Não existem comandos de compra, venda, saque, risco ou autorização de gasto. O serviço está saudável e enviou batimento às 16:27 |
| Backups | **Parcial** | Há backup diário do banco (último 15/12 14:19), das contas (15:06) e da pesquisa (15:06). **Todos ficam no mesmo disco da VPS**, e a restauração não foi testada nesta auditoria |
| Custo de IA | **Dentro do teto diário**, em risco no mensal | Ver abaixo |
| **Frontend ↔ backend** | **FALHA** | Ver abaixo |
| **Carteira na tela = backend** | **Não atendido** | Consequência da falha anterior |

## Falha 1 (crítica): nenhum frontend público está conectado ao backend

- **O domínio oficial não aponta para a VPS.** Ele é servido pela Lovable (por trás da Cloudflare). O build publicado só conversa com o Lovable Cloud e não faz nenhuma referência à API da VPS.
- **O frontend da VPS não alcança a API.** Ele foi construído para chamar `https://api.quant.palaciododigital.com.br`, mas esse nome **não existe no DNS público**. A Caddy da VPS está pronta para os dois domínios e responde corretamente quando o nome é forçado para o IP da VPS.

Consequências:

- A carteira, a Central, o WebSocket e as reuniões reais **não chegam a nenhum navegador**.
- O que aparece na web é o modo demonstração, que não representa o estado do backend.
- O backend continua funcionando, e o Telegram é hoje o único canal real com o proprietário.

Para corrigir é preciso uma **decisão do proprietário**. Pela regra vigente, o DNS não pode ser alterado sem autorização. A sugestão, que só altera estes dois nomes, é:

1. criar o registro DNS `api.quant` apontando para a VPS;
2. escolher como o domínio do frontend deve funcionar:
   - apontar para a VPS (que já serve a Fase 20); ou
   - manter na Lovable e configurar nela a URL da API.

### Atualização: DNS da API criado (15/12/2026, com autorização do proprietário)

- **O que foi feito:** foi acrescentado um único registro A, `api.quant`, apontando para a VPS, com TTL de 300. Nenhum outro registro do domínio foi alterado.
- **Verificação:** o registro foi confirmado no DNS autoritativo e no 8.8.8.8. `https://api.quant…/health` responde 200 com certificado válido e `{"status":"ok","mode":"simulacao","real_money":false}`. O CORS aceita a origem do domínio oficial.
- **Pendente:** o domínio oficial continua servindo o build da Lovable, que não tem URL de API configurada (`CLOUD_RETIRED = false` em `src/services/config.ts` do frontend). Por isso a web ainda não mostra o estado real. Isso depende de uma segunda decisão do proprietário:
  - (a) apontar `quantraderai` para a VPS, que já serve a Fase 20 com a API configurada; para voltar, basta recolocar os registros A e AAAA da Lovable; ou
  - (b) fazer a virada no frontend da Lovable.

### Atualização: domínio oficial apontado para a VPS (15/12/2026, com autorização do proprietário)

- **O que mudou:** só os dois registros de `quantraderai`.
  - O A passou de `185.41.148.236` para o IPv4 da VPS.
  - O AAAA passou de `2a07:8240::236` para o IPv6 da VPS.
  - Antes da troca, o certificado da Caddy foi conferido por IPv4 e por IPv6.
- **Verificado:**
  - o DNS autoritativo, o Google e a Cloudflare já devolvem a VPS;
  - o site responde com `Via: 1.1 Caddy` e certificado válido;
  - a página e os arquivos CC0 da ilha respondem 200;
  - no navegador, a ilha carregou com a portaria de login "Supabase oficial".
- **Para voltar:** basta recolocar os valores antigos do A e do AAAA. O projeto continua publicado na Lovable.
- **Pendente:**
  - validar com o login do proprietário a Central, a carteira, a Testnet e o WebSocket reais;
  - confirmar que a conta do proprietário existe no Supabase oficial.

### Validação com o login do proprietário no domínio oficial (15/12/2026, 17:45 UTC)

- **Login:** o login oficial com papel de Proprietário e 2FA foi confirmado pelo servidor.
  - `auth/me`, carteira, Central, risco, reuniões, custos e escritório responderam 200.
  - O WebSocket `/ws/events` foi aceito, e a tela indica "tempo real".
- **Carteira de simulação (tela = backend):**

  | Item | Valor |
  |---|---|
  | Patrimônio e caixa | 10.000,00 USDT |
  | Posições | 0 |
  | Operações | 0 |
  | Custo de IA | 0,41 |
  | Funcionários informados pelo backend | 24 |

  A "última reunião 14:00" exibida é a reunião das 17:00 UTC no horário de Brasília. Os ciclos estão em dia.
- **Carteira da Testnet (tela = banco da conta = corretora):**
  - patrimônio e caixa de 999,04206911 USDT;
  - 1.000 USDT alocados, ordem máxima de 100 USDT, perda diária máxima de 3%;
  - saque bloqueado, reconciliação conferida;
  - 4 ordens técnicas, com preços e taxas idênticos às execuções na corretora.
- **Defeito encontrado e corrigido:** a carteira única chamava `/api/testnet/*`, rota inexistente, e recebia 404 a cada minuto.
  - A correção está no commit `ccbb0cb` do frontend e foi implantada às 17:40 UTC, com a reserva `reserva-193876e`.
  - Depois dela, `/api/binance-testnet/status` e `/posicoes` respondem 200.
- **Detalhe visual, não corrigido porque o visual está congelado:** os valores da Testnet aparecem com 16 casas decimais.
- **Comportamento esperado:** a sessão do login oficial fica só na memória da aba, então recarregar a página volta à tela de login.

### Pendências da Fase 21 resolvidas (15/12/2026, 17:45–18:10 UTC)

**Restauração do banco testada**

- O dump de 15/12 às 14:19 foi restaurado num Postgres temporário, sem rede e já removido.
- As 20 tabelas voltaram. Os eventos ficaram em **3.438, exatamente o número da produção até o horário do backup**.

**Falha encontrada: a Testnet nunca tinha sido copiada no backup**

- O contêiner `backup-contas` rodava uma imagem de 14/12, anterior à Fase 10, que copiava só as carteiras de simulação.
- **Correção:** só esse contêiner foi recriado com a imagem atual. API, worker, Telegram e laboratório não foram tocados.
- **Resultado do novo backup (`contas-20261215T174913Z`):**
  - inclui `testnet/`;
  - a integridade dos 4 bancos está ok;
  - a restauração de teste trouxe 4 ordens, 4 execuções e 21 registros de auditoria, iguais aos da produção.

**Circuit breaker na Testnet coberto por teste**

- O novo teste `test_circuit_breaker_de_perdas_seguidas_na_conta` reproduz a sequência completa:
  1. três stop-loss seguidos;
  2. a quarta compra é recusada ("circuit breaker: perdas consecutivas");
  3. a conta não para e o limite diário não é atingido;
  4. depois de 240 min, a compra volta a ser permitida.
- Rodou junto com `test_fase10_testnet`, `test_risk` e `test_protection`: **78 aprovados**.
  - O ambiente foi um contêiner descartável da imagem da produção, com pytest e httpx instalados só dentro dele.
- **A conta real da Testnet já tem 2 perdas seguidas**, vindas dos testes técnicos. A próxima perda aciona o resfriamento de 240 min, como previsto.

**Achados novos**

- A venv local `audit/.venv` não tem `fastapi` nem `cryptography`. Nela, os testes da Testnet e da API são **pulados em silêncio**, então um "suíte aprovada" vindo dessa venv não cobre essas partes.
- **Versões diferentes em produção:**
  - o worker roda a imagem `498b7cc`, enquanto a API roda `76d4f3f`;
  - não foi alterado, para não interromper os agentes;
  - alinhar exige uma janela combinada.
- Existe outro banco de Testnet fora do volume, em `/opt/palacio-binance-dados/contas/testnet/`, vindo do checkout antigo. Ele não entra no backup e não foi apagado.

**Cópia fora da VPS (autorizada pelo proprietário em 15/12, sem custo)**

- Uma tarefa agendada no PC do proprietário ("Palacio - copia dos backups", todo dia às 16:00, horário local) copia três grupos:
  - os dumps do banco;
  - os pacotes das contas, Testnet incluída;
  - os pacotes de preservação da pesquisa.
- Na VPS, a tarefa só lê. Cada arquivo é conferido pelo sha256 da VPS, e o PC guarda 30 dias.
- **Primeira cópia:** 13 arquivos (3,2 MB), com todos os sha256 conferidos.
- A segunda execução, pelo agendador, não copiou nada repetido.
- O script e a pasta ficam só no PC e não vão para o repositório. Para desligar, basta desabilitar a tarefa no Agendador de Tarefas.
- **Limite:** a cópia depende de o PC estar ligado; se estiver desligado, a tarefa roda quando ele voltar.

## Falha 2: o teto mensal de IA será atingido no meio do mês

- **Gasto até agora:** em 15/12 (a IA começou às 04:00 UTC) foram US$ 0,4117 em 72 chamadas e 256 mil tokens.
  - 14 dessas chamadas (19%) tiveram formato inválido; foram pagas e descartadas, todas antes da correção da Fase 18.
- **Gasto por agente:**

  | Agente | Gasto |
  |---|---|
  | CHALLENGER | US$ 0,154 |
  | MAGNUS | US$ 0,125 |
  | STRATEGIST | US$ 0,115 |
  | ORACLE | US$ 0,007 |
  | SUPERVISOR | US$ 0,007 |
  | PULSE | US$ 0,003 |

- **Projeção:** com cerca de US$ 0,035 por reunião do conselho (medição da Fase 19), o gasto fica em US$ 0,35 a 0,42 por dia. Nesse ritmo, o teto de **US$ 5/mês acaba em 12 a 14 dias**. Depois disso o conselho fica sem IA até o mês seguinte, porque `PALACIO_RULES_FALLBACK=0`.
- **Encaminhamento:** isto é matéria da Fase 23. O caminho é medir por ablação se o conselho com IA decide melhor que o cálculo determinístico. Os tetos não devem ser aumentados.

## Fatos financeiros (sem nenhum dado inventado)

**Simulação principal**

- 10.000 USDT em caixa, nenhuma posição.
- **0 ordens e 0 execuções desde o início.**
- 54 decisões, **todas WAIT**.

**Binance Spot Testnet** (conta do proprietário)

- 1.000 USDT alocados.
- Saldo gerido de **999,04 USDT**.
- 4 ordens, todas de **teste controlado**: 2 idas e voltas de cerca de US$ 20 em BTC, para validar duplicidade e parada de emergência.
- O resultado de −0,96 USDT corresponde a taxas e ao resíduo não negociável. **Não é resultado de estratégia.**
- O modo automático foi **ligado pela conta do proprietário** em 15/12 às 03:44 UTC e continua ligado. Desde então não houve nenhuma ordem automática, porque todas as decisões foram WAIT.

**Previsões**

- Só o TREND registra previsões: 54, todas SELL.
- Apenas 6 foram avaliadas, com 6 acertos. **A amostra é pequena demais** para qualquer conclusão e não pode ser usada como evidência de vantagem.

**Conclusão financeira:** não há resultado de estratégia, ROI ou vantagem estatística a relatar. O sistema está corretamente em caixa (WAIT).

## Funcionalidades incompletas, experimentais ou desconectadas

1. **Integração web ↔ backend:** desconectada (falha 1).
2. **Circuit breaker:** nunca exercitado em condição real. Falta teste automatizado de ponta a ponta com sequência de perdas simuladas.
3. **Backups:** sem cópia fora da VPS e sem teste de restauração registrado.
4. **Agentes de fontes:**
   - ORACLE e PULSE somam 30 dos 38 `agent_error`, ligados às fontes de notícia; a CoinDesk responde 429 (fonte degradada, Fase 19).
   - CHALLENGER, MAGNUS, STRATEGIST e SUPERVISOR têm 2 erros cada.
5. **Previsões:** só 1 dos 24 agentes produz previsões avaliáveis. A calibração dos demais não é mensurável hoje.
6. **Duas cópias do backend na VPS:**
   - `/opt/palacio-quant-ai` é a que está em uso;
   - `/opt/palacio-binance` é um checkout antigo.

   Não foram removidas (regra de não excluir dados).
7. **Contêiner órfão:** a Ollama local aparece como órfã no projeto Compose. Está ativa e não foi removida.
8. **Alteração não versionada:** `research/fase063/deploy/configs.json` está modificado no servidor sem commit.
9. **Frontend da Fase 20:** a ilha está implantada na VPS, mas não é vista no domínio oficial (falha 1).
   - O travamento de 3 a 5 s na primeira visita, por compilação de shaders, ficou pendente por decisão de congelar o visual.

## Infraestrutura

| Recurso | Uso |
|---|---|
| Contêineres | 15 ativos |
| Carga | 0,09 |
| RAM | 1,9 de 7,9 GB |
| Disco | 28% de 96 GB |
| Maiores consumidores | Ollama 244 MB, worker 118 MB, API 94 MB, Telegram 87 MB |

O custo do plano da VPS não foi consultado; precisa ser informado pelo proprietário ou lido no painel da Hostinger.

## Critérios que ainda impedem a conclusão técnica

1. Conectar a web ao backend real. Depende da decisão sobre o DNS.
2. ~~Ter cópia de backup fora da VPS e teste de restauração~~: feito em 15/12 (cópia diária no PC do proprietário).
3. ~~Ter teste de ponta a ponta do circuit breaker e da perda diária na Testnet~~: feito em 15/12 (78 aprovados).
4. ~~Validar a Central, a carteira, a Testnet e o WebSocket com o login do proprietário~~: feito em 15/12 às 17:45 UTC.

A viabilidade financeira é uma questão **separada** (Fases 22 a 25). Hoje não existe estratégia aprovada nem vantagem estatística demonstrada.
