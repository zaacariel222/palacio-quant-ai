# Fase 12.2: conclusão operacional e proteção patrimonial (15/12/2026)

- **Backend:** `claude/correcoes-beta-064` (commit 23c5d6e). API e trabalhador rodam 966481f na VPS desde 02:17 UTC; a versão anterior ficou guardada como `palacio-quant-ai:reserva-84a3b80`.
- **Frontend:** 680c4ec na VPS; a versão anterior ficou guardada como `palacio-frontend:reserva-94e1cfc`.
- **Garantias:** nenhuma chamada paga, nenhum dinheiro real, nenhuma credencial alterada e nenhum privilégio concedido.

## 1. Finalização

| Item | Situação | Evidência |
|---|---|---|
| Assistente de IA | Na VPS e funcionando | Em produção, os passos 1, 2, 3 e 6 aparecem pendentes (sem chave, sem verificação, teto diário do servidor 0, sem autorização) e os passos 4 e 5 concluídos. Teto efetivo: US$ 0/dia e US$ 20/mês. |
| Relatório diário | Na VPS e na Central | Em produção, o relatório de 15/12 traz 6 reuniões, 144 análises e 6 sinais (SELL do TREND), 0 decisões aceitas e o motivo de cada espera. Rota `/api/relatorio-diario`, com teste. |
| Auditoria de influência | Concluída (seção 4) | `docs/fase-12/auditoria/`, gerada a partir de `sinais.jsonl` exportado da VPS. |
| Roteiro da Testnet | Comando executável | `/root/palacio-testnet-producao.sh validar` faz 11 etapas: saldo, compra, reconciliação, carteira, histórico, duplicação, parada de emergência, venda, reconciliação, retomada e saldo final. As ordens levam o rótulo `teste_controlado`, separado das decisões do `conselho`. Testado com uma corretora simulada; **não foi executado na Testnet real porque falta a chave**. |
| Suíte e CI | 272 aprovados, 8 pulados | O CI falhava desde a Fase 10. A causa: o comando `pytest` do CI não encontrava o pacote `research`, e isso derrubava a coleta. Corrigido em `pyproject.toml` (23c5d6e). Reproduzi a falha localmente com o mesmo comando do CI e a correção fez a suíte passar. |
| 100 × 104 experimentos | Reconciliado | O banco guarda 104 registros: os 100 experimentos atuais e os 4 walk-forwards anteriores à correção da Fase 11. Esses 4 ficaram com a chave antiga e foram preservados como histórico; os 100 atuais estão concluídos. Nenhum checkpoint foi apagado. |

## 2. Proteção patrimonial (experimento, `research/fase11/protecao.py`, versão 2fddf5ac538c)

**Como foi feito**
- Parâmetros declarados antes de rodar, com valores de manual e nenhuma busca; por isso nenhum dado de validação foi usado para ajuste.
- Custos: oficial de 0,15% por lado e adverso de 0,30% por lado.
- A coluna "oportunidade perdida" e a coluna "perda evitada" medem, em cada dia, a diferença de exposição em relação à estratégia original.
- Resultado completo: `docs/fase-12/protecao-2fddf5ac538c.md`.

| Mecanismo | DD mediano | Pior DD | Sharpe mediano | Retorno mediano | Candidatas com DD < 40% |
|---|---|---|---|---|---|
| original | −65,8% | −76,5% | 1,16 | +11 373% | 0/9 |
| vol_alvo | −39,1% | −48,2% | 1,17 | +1 027% | 5/9 |
| adverso | −59,4% | −66,7% | 1,18 | +8 635% | 0/9 |
| perda_maxima | −54,3% | −71,8% | 1,18 | +8 772% | 0/9 |
| regime | −49,8% | −70,0% | 1,07 | +3 546% | 0/9 |
| caixa_minimo | −64,5% | −76,0% | 1,18 | +9 809% | 0/9 |
| **conjunto** | **−26,4%** | **−34,3%** | 1,15 | +561% | **9/9** |

Carteira com as 9 candidatas desde 2020:

| Versão | Retorno | Drawdown |
|---|---|---|
| Original | +4 713% | −51,3% |
| Original com teto por ativo e corte por correlação | +4 296% | −42,2% |
| Conjunto | +240% | −20,4% |

**Conclusões honestas**
- O conjunto de proteções derruba o drawdown para 23% a 34% nas 9 candidatas. O custo é grande: o retorno cai de 10 a 50 vezes, e a exposição média passa de cerca de 50% para cerca de 18%.
- O Sharpe praticamente não muda. P(Sharpe da protegida > Sharpe da original) fica entre 0,20 e 0,66, ou seja, **nenhuma melhora significativa no retorno ajustado ao risco**. A proteção troca retorno por estabilidade; ela não cria vantagem.
- O dimensionamento por volatilidade é o mecanismo que, sozinho, mais reduz o drawdown. Redução em períodos adversos, perda máxima e permanência mínima em caixa, sozinhos, quase não ajudam.
- Em SOL, o conjunto não encurta o tempo de recuperação: ficou até 1 001 dias abaixo do pico.
- No trecho final da série (os últimos 30%), a SOL protegida tem retorno negativo.
- Todo esse histórico já tinha sido examinado antes. Só o campeonato prospectivo valida alguma coisa.

## 3. Campeonato prospectivo (`research/fase11/campeonato.py`)

- **Carteiras:** 9 candidatas × (original e protegida), 3 de comprar e manter (uma por ativo), caixa e o sistema oficial lido do banco. Todas começam com 10 000.
- **Execução:** preço de fechamento diário com custo oficial; histórico só de inserção.
- **Pré-registro:** `campeonato/registro.json` guarda o hash das regras. Se as regras mudarem, o campeonato para, em vez de reescrever o registro.
- **Critérios de aprovação e rejeição:** fixados no cabeçalho do arquivo. Nenhuma promoção é automática; uma aprovação vira apenas proposta ao proprietário.
- **Agendamento:** roda junto com a rotina diária das carteiras (cron às 00:20 UTC).
- **Primeira execução:** 15/12 às 02:21 UTC, com o registro de hash `e0584b81ade07ab6`.
  - As 18 carteiras das candidatas estão fora do mercado, porque todos os sinais estão vendidos; seguem em 10 000.
  - As 3 carteiras de comprar e manter compraram e ficaram em 9 985 depois do custo de 0,15%.
  - Caixa segue em 10 000.

## 4. Auditoria individual dos 24 agentes (20 reuniões exportadas)

**Validação do método:** a regra do conselho reproduziu a decisão gravada em 20 de 20 reuniões, o que confirma que o leave-one-out está fiel.

**Influência nas decisões**
- Nenhum agente alterou decisões reais: o TREND disse SELL sem haver posição, então a decisão foi WAIT de qualquer jeito.
- No cenário contrafactual em que o TREND dissesse BUY, só o **VOLUME** mudaria decisões (em 7 de 20 reuniões, sendo o único a vetar).
- Os outros 18 agentes de regras **não têm influência mensurável** na decisão: só informam o conselho de IA, que está desconectado.
- EXECUTOR e AUDITOR atuam depois da decisão, por construção.

**Repetição**
- Resumos constantes (1 ou 2 textos diferentes ao longo das 20 reuniões): CAPITAL, GUARDIAN, MACRO, PULSE, SENTINEL, SHIELD, EXECUTOR e AUDITOR.

**Memória sem uso**
- Os 18 agentes de regras gravam memória a cada reunião, mas nenhuma decisão a lê. Só os 4 conselheiros de IA leem a própria memória.

**Fontes indisponíveis**
- SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS: chave ausente.

**Custos**
- Custo de IA zero para todos.

**Qualidade e prejuízos evitados**
- Sem amostra suficiente para ninguém: 0 dos 30 sinais resolvidos exigidos. **Nenhum desempenho foi atribuído.**

**Conclusão:** hoje, quem decide de fato é só o TREND, com o VOLUME como veto em potencial. O conselho de 24 só passa a operar como conjunto com a IA ligada.

## 5. Pendências que dependem só do proprietário

1. Papel `proprietario` e 2FA na conta `e87184f5…`: o comando SQL já existente está no relatório da Fase 12.1.
2. Chave Anthropic e `PALACIO_AI_MAX_DAILY_USD=0.66` no `.env` do servidor, seguidas da autorização das chamadas no painel.
3. Chave HMAC da Testnet, seguida de `/root/palacio-testnet-producao.sh conectar` e depois `validar`.
