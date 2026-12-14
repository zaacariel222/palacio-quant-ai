# AGENT_SIGNALS_EXPORT — contrato de dados (esquema 1.1)

Exportação dos sinais individuais dos 24 agentes do PALÁCIO QUANT AI. É só para pesquisa: a auditoria de contribuição feita pelo Grok.
Gerador: `research/fase10/exportar_sinais.py`. Testes: `tests/test_fase10_exportacao.py`.

## Garantias

| Garantia | Como é cumprida |
|---|---|
| Registros originais preservados | Lê a tabela `audit` (`event='meeting'`) numa conexão PostgreSQL somente leitura (`read_only`). Não grava nada no banco. |
| Reprodutível | Janela fixa `[inicio, fim)` em UTC. Ordenação determinística (`ts_utc`, `ativo`, `agent_id`). Usa só candles de 1 h já fechados da API pública. A mesma janela, com o mesmo corte de resultados, gera os mesmos bytes. O `manifesto.json` traz o SHA-256 dos registros de origem e de cada arquivo. |
| Sem dados pessoais ou credenciais | As reuniões são do sistema e não contêm conta de cliente. Os campos seguem uma lista fechada. Os textos passam por um filtro que remove e-mails, UUIDs, tokens JWT/Bearer, chaves longas e endereços IP. Nenhuma credencial é lida. |
| Fora do GitHub | A saída fica na VPS, em `/var/lib/palacio-exportacoes/sinais_<inicio>_<fim>/`. Os arquivos de dados nunca entram no repositório. |
| Não é recomendação | Todos os sinais foram registrados em simulação. Os resultados posteriores não provam rentabilidade. |

## Arquivos

- `sinais.jsonl`: uma linha JSON por agente por reunião, com chaves ordenadas.
- `sinais.csv`: o mesmo conteúdo. As listas aparecem como texto JSON.
- `grok/<AGENTE>_<ATIVO>_<INTERVALO>.json`: formato do contrato do laboratório (`research/grok/phase09/agent_signal_contract.md`, branch `grok/global-quant-research`): `{agent, symbol, interval, signals:[{open_time, signal, confidence}], sha256}`. `signal` vale 1 (BUY), -1 (SELL) ou 0 (WAIT) e é causal: `open_time` é o candle fechado ANTES da decisão. Há duas extensões compatíveis. Primeira: `signal: null` com `status` quando o agente não produziu sinal (`desconectado`, `ciclo_falhou`, `sem_dados`, `sem_evento`), para que a falta de sinal nunca vire 0. Segunda: `origin`, que vale `registrado` (sistema real) ou `replay_deterministico`. `confidence` é nulo porque o sistema não a produz.
- `manifesto.json`: janela, corte dos resultados, número de reuniões e de linhas, agentes presentes, faixa de ids de `audit` e os SHA-256.

## Campos (uma linha = um agente numa reunião)

| Campo | Tipo | Significado |
|---|---|---|
| `schema_version` | texto | `"1.0"` |
| `meeting_id`, `cycle_id` | texto | Identificadores internos da reunião e do ciclo. São do sistema, não de pessoas. |
| `agent_id` | texto | `NN_codinome`, por exemplo `07_trend`. |
| `agente`, `modo`, `modelo` | texto | Codinome. Modo: `calculo`, `ia`, `regra` ou similar. Modelo de IA, se houve um. |
| `ativo`, `intervalo` | texto | Por exemplo `BTCUSDT` e `1h`. |
| `ts_utc` | ISO-8601 | Momento da reunião. |
| `open_time_ms` | inteiro | Abertura do último candle fechado usado na decisão (ms UTC). |
| `status` | texto | `ok`, `desconectado`, `sem_evento`, `com erro` etc. Um agente sem `ok` não contribuiu. |
| `sinal` | texto | `BUY`, `SELL` ou `WAIT`. Nos analistas factuais, `WAIT` significa "sem voto direcional" (eles entregam evidência, não direção). |
| `confianca` | número/nulo | O sistema ainda não produz confiança por agente, por isso fica nulo. Não é preenchido por estimativa. |
| `regime_tendencia` | texto/nulo | `alta` ou `baixa`: preço de referência contra a SMA de 100 candles de 1 h. |
| `volatilidade_24h_pct` | número/nulo | Desvio-padrão dos 24 retornos horários anteriores, em %. |
| `justificativa` | texto | Resumo do agente, filtrado, com até 600 caracteres. |
| `incertezas`, `vetos_do_agente` | lista | Incertezas e objeções declaradas pelo agente. |
| `decisao_conselho`, `decisao_justificativa` | texto | Decisão final da reunião e o motivo. |
| `tipo_wait` | texto/nulo | `falha_tecnica`, `sem_evento`, `bloqueio_protecao`, `decisao_do_conselho`, `sem_posicao_para_vender`. Nulo antes da Fase 09. |
| `evento` | texto/nulo | Gatilho que justificaria chamar a IA naquela hora. |
| `vetos_risco`, `risco_aprovado` | lista, booleano/nulo | Motivos de recusa do motor de risco independente. |
| `ordem_executada` | booleano | Houve execução simulada na carteira do sistema. |
| `versao_codigo`, `versao_agente` | texto/nulo | Commit implantado e hash da configuração do agente. São gravados a partir de 14/12/2026; antes disso ficam nulos. |
| `custo_ia_reuniao_usd` | número | Custo de IA da reunião inteira. O sistema não mede o custo por agente dentro da reunião. |
| `custo_ida_volta_estimado_pct` | número | 0,30: premissa de taxa mais derrapagem usada no cálculo líquido. |
| `preco_referencia` | número/nulo | Fechamento do candle encerrado na hora da reunião. |
| `retorno_1h_pct`, `retorno_4h_pct`, `retorno_24h_pct` | número/nulo | Variação do preço depois da reunião. Nulo enquanto o candle não tiver fechado. |
| `acerto_direcao_1h`, `acerto_direcao_4h`, `acerto_direcao_24h` | booleano/nulo | Apenas para `BUY` e `SELL`. |
| `retorno_liquido_24h_pct` | número/nulo | Retorno de 24 h no sentido do sinal, menos 0,30%. Apenas para `BUY` e `SELL`. |

## Como gerar (na VPS)

```bash
cd /opt/palacio-quant-ai && set -a && . ./.env && set +a
docker run --rm --network palacio-quant-ai_default \
  -e DATABASE_URL="postgresql://palacio:${POSTGRES_PASSWORD}@postgres:5432/palacio" -e PYTHONPATH=/repo \
  -v "$PWD":/repo:ro -v /var/lib/palacio-exportacoes:/exportacoes -w /repo palacio-quant-ai:latest \
  python -m research.fase10.exportar_sinais --inicio 2026-12-13T00:00 --fim 2026-12-15T00:00 --saida /exportacoes
```

## Registro automático de tudo, inclusive WAIT e falhas

- Cada reunião grava os 24 relatórios: `ok`, `desconectado`, `sem_evento`, `sem_dados` e a decisão, inclusive WAIT com `tipo_wait`.
- Quando o ciclo de um ativo falha numa hora, o worker grava `cycle_failed_hour`, uma vez por ativo e hora. Na exportação, isso vira uma linha por agente com `status=ciclo_falhou` e sinal nulo.
- Horas sem reunião e sem falha registrada (por exemplo, serviço parado) aparecem em `manifesto.horas_sem_registro`. Elas não são preenchidas.

## Limites conhecidos (leia antes de concluir algo)

- A amostra é pequena: há reuniões desde 13/12/2026, duas por hora (BTC e ETH).
- Até agora só o TREND emitiu sinal direcional. Os outros analistas entregam fatos, e os quatro agentes do conselho com IA (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS) estão desconectados por falta de chave paga. Por isso a contribuição individual desses agentes não pode ser medida por acerto de direção.
- Os agentes recebem os mesmos candles e alguns se sobrepõem: TREND e CHRONOS usam SMA 10/30; GUARDIAN, CAPITAL e SHIELD leem a mesma carteira. Leve isso em conta ao medir redundância.
