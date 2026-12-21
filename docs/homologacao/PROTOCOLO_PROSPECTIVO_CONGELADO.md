# Protocolo de validação prospectiva (CONGELADO)

Branch `claude/m5-rentabilidade`. SIMULAÇÃO: sem dinheiro real, sem chamada paga, sem credencial, sem produção. Esta infraestrutura **não foi executada em produção** e **nenhuma coleta real foi feita** (só testes com dados sintéticos e rede mockada).

* Especificação máquina-legível: `research/homologacao/prospectivo/protocolo_prospectivo.json`.
* Hash SHA-256 (arquivo separado `protocolo_prospectivo.sha256`, fim de linha normalizado para LF): `e708f12a59ac1da1b87f18e24cde34159e5addb0cccaa44da32a66493f4f195f`.
* O avaliador e os testes (`tests/test_prospectivo.py`) recusam qualquer divergência de hash. Alterar o protocolo = invalidar o teste prospectivo; um novo protocolo exige novo arquivo, novo hash e nova data.

## 1. O que está congelado
* **Janela:** candles diários fechados com `open_time` ≥ 2026-12-16 00:00 UTC (nunca lidos antes; fora de qualquer experimento retrospectivo).
* **Estratégias candidatas:** H-LF1, H-LF2, H-LF3 (`PRE_REGISTRO_BAIXA_FREQUENCIA.md`), M5-2 e M5-3 (`PRE_REGISTRO_M5.md`), com os parâmetros do JSON (idênticos às constantes do código; teste automático). M5-4 (funding) e HF-2 constam como **não avaliadas** (exigem dados/implementação que este protocolo inicial não coleta).
* **Execução e custos:** sinal no fechamento de d, ordem na abertura de d+1; spot, sem alavancagem, sem venda a descoberto; custo oficial 0,10% (taxa observada) + 0,05% (slippage estimado) por lado; estresse 0,15% + 0,20%.
* **Benchmarks:** caixa, comprar e manter 50/50, B&H de exposição equivalente, controle aleatório de giro equivalente (1.000 trajetórias).
* **Regras de risco:** sem alavancagem; alerta (apenas marcação "EM OBSERVAÇÃO", sem ação automática) se a queda máxima simulada passar de −30%.
* **Estatística:** bootstrap estacionário (bloco 20, 5.000), Holm sobre a família, α = 0,05 unilateral, Sharpe deflacionado com N = 154 (e 300), semente 20261222.

## 2. Pontos de acompanhamento de 30, 60 e 90 dias — ADVERTÊNCIA
**Não são evidência estatística suficiente.** São marcos para detectar falhas e reprovar cedo. Nenhum deles pode aprovar uma estratégia: o veredito é `INCONCLUSIVO` ou `SINAL DE REPROVAÇÃO PRECOCE` (a partir de 60 dias, limite superior do IC95% do retorno diário médio contra o caixa < 0).
Como os sinais usam janela de 30 dias, os marcos são contados em **dias de simulação após 30 dias de aquecimento dentro do próprio arquivo**: 30/60/90 dias de simulação = 61/91/121 candles por ativo (cerca de 2, 3 e 4 meses corridos). Antes disso o relatório diz `dados insuficientes` e não calcula nada.

### Poder estatístico em cada ponto (premissas abaixo; é um TETO)
Poder de detectar Sharpe anual verdadeiro S (teste unilateral de Sharpe > 0, α = 0,05/6 = 0,0083):
| Dias de simulação | S = 0,5 | S = 1 | S = 2 | S = 3 | Sharpe mínimo detectável com 80% de poder |
|---|---|---|---|---|---|
| 30 | 1,2% | 1,8% | 3,4% | 6,3% | 11,3 |
| 60 | 1,4% | 2,3% | 5,7% | 11,9% | 8,0 |
| 90 | 1,6% | 2,9% | 8,1% | 18,3% | 6,5 |
Para Sharpe 1 com 80% de poder: ≈ 3.821 dias (≈ 10,5 anos), coerente com `REVISAO_ESTIMATIVA_10_5_ANOS.md`.
Premissas: retornos diários i.i.d. normais (cripto tem caudas pesadas e clusters de volatilidade: o poder real é menor); Sharpe verdadeiro constante; sem deflação por N testes (reduziria ainda mais); o teste contra o B&H de exposição equivalente tem menos informação que contra zero, então estes números são um limite superior. **Conclusão: nos marcos de 30/60/90 dias só é possível reprovar com sinal forte; aprovar não é possível.**

## 3. Confirmatório
Só a partir de 365 dias de simulação, com os 6 critérios do JSON (família de 10 testes, N = 164). O cálculo confirmatório **não está automatizado nesta versão**: o avaliador só informa "não atingido"/"elegível". Mesmo aprovado, o resultado é "candidata a sombra", nunca produção automática (exige autorização do fundador).

## 4. Componentes
| Arquivo | Função |
|---|---|
| `research/homologacao/prospectivo/pr_coletor.py` | Coletor **manual** de candles diários fechados BTC/ETH. Host `data-api.binance.vision`, rota `/api/v3/klines` (dados públicos, somente leitura), ≤ 1 requisição/s, ≤ 10 por execução, sem retentativas, exige digitar `CONFIRMO` num terminal, recusa `PALACIO_AMBIENTE=vps/producao` e arquivo dentro do repositório. **Nunca agendar; nunca na VPS.** |
| arquivo de dados (local, fora do git) | JSONL append-only; cada linha tem `prev_hash` e `hash` (SHA-256 encadeado). Recusa: candle com `open_time` < 2026-12-16, candle não fechado, lacuna, valor diferente de um candle já gravado (adulteração), cadeia quebrada (linha alterada/removida). Lote tudo-ou-nada. |
| `pr_avaliador.py` | Lê **só** o arquivo (cadeia verificada), calcula as estratégias congeladas e emite o relatório de 30/60/90 dias. |
| `pr_spec.py`, `pr_congelar.py` | Carrega o protocolo verificando o hash; gerador único (recusa sobrescrever). |

## 5. Uso (operador, no próprio computador)
```
# coleta (manual; pede confirmação; nunca na VPS)
python research/homologacao/prospectivo/pr_coletor.py --arquivo <pasta fora do repositório>/candles_prospectivos.jsonl
# avaliação
python research/homologacao/prospectivo/pr_avaliador.py --arquivo <mesmo arquivo>
```
Dados reais coletados nunca entram no git; só agregados (relatórios).

## 6. Limites e não verificado
O host de dados e o formato de `klines` seguem a documentação pública da Binance conforme conhecida; **não foi feita nenhuma chamada real** para verificá-los. A primeira execução real deve ser acompanhada pelo operador. O coletor não guarda funding. A premissa de independência dos retornos limita o poder calculado.
