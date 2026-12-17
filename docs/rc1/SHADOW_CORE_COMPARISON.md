# Núcleo de 6 módulos em sombra: comparação com a produção (Fase 24-K)

> Autorizado pelo dono em 17/12/2026. Ambiente isolado, sem dinheiro real e sem tocar a produção, as carteiras oficiais, o V3 ou a observação B.

## 1. O que está instalado
| Item | Valor |
|---|---|
| Janela oficial | velas de **18/12/2026 00:00 UTC a 17/01/2027** (30 dias). Depois disso o script para sozinho. |
| Ciclo | Timer `palacio-sombra-nucleo`, todo hora no minuto :07 (a produção decide por volta do :00:09) |
| Comparação | Timer `palacio-comparar-nucleo`, todo dia às 05:00 UTC. Resultado em `/var/lib/palacio-24k/sombra_nucleo/comparacao/AAAA-MM-DD.json` e `ultimo.json` |
| Código congelado | `/var/lib/palacio-24k/codigo` (branch `claude/fase-24k-rc1`, commit 73a312d). sha256 de cada arquivo em `CONGELAMENTO.json`; impressão total `9752562f…`, congelada em 17/12 20:46 UTC, **antes** do início da janela. Se algum arquivo mudar, o ciclo não roda e grava uma falha, que a supervisão avisa. |
| Dados | Exatamente as velas que a produção usou: lidas da tabela `candles` da produção por `COPY`, somente leitura |
| Isolamento | Contêiner `--network none`, `--read-only`, usuário 10001, 768 MB e meia CPU, **sem nenhuma variável de ambiente da produção**. Cada lado tem a sua carteira simulada (US$ 10.000) num SQLite próprio. |
| Limites de risco | Os mesmos da produção (`config/risk_limits.yaml`, sem alteração) |

## 2. Os três lados comparados
1. **Produção:** 24 agentes, código 82f58e3, com IA (conselho) e o portão anterior à 24-J.
2. **pipeline24j** (sombra): 24 agentes com as correções da 24-J, **só com regras**.
3. **nucleo** (sombra): núcleo de 6 módulos, **só com regras**.

A sombra **não usa IA**, para não fazer chamadas pagas nem dividir o orçamento de US$ 0,50 por dia da produção. Consequência declarada: o veto da IA no núcleo não é exercido na sombra. Tudo o que a IA muda aparece do lado da produção.

## 3. Como cada divergência é classificada (por hora e ativo)
| Causa | Regra | Significado |
|---|---|---|
| `implementacao` | o núcleo e o pipeline24j decidiram diferente | **Defeito:** são as mesmas regras. Precisa ser 0. A supervisão avisa qualquer ocorrência. |
| `falha_sombra` / `falha_producao` | um dos lados falhou ou não tem a reunião da hora | Falha operacional |
| `carteira_diferente` | a produção e a sombra já estavam em posições diferentes | Consequência de uma divergência anterior, não uma causa nova |
| `falha_ia_producao` | a produção ficou em WAIT por falha técnica da IA | Falha da IA |
| `ia` | a produção usou a IA (custo maior que zero ou relatório de IA válido) e decidiu diferente da regra | **Divergência causada pela IA** |
| `regras_24j` | a produção nem chamou a IA, e a regra corrigida agiria diferente | Efeito das correções da 24-J (portão e objeções consultivas) |

Também são registrados: exposição (atual e máxima), ordens, custos (taxa e deslizamento), custo de IA, latência (mediana e p95), horas perdidas, parada e reconciliação, e a integridade das trilhas.

## 4. Estado inicial (17/12/2026)
- Ciclo de instalação (vela das 19:00 de 17/12): os dois lados ficaram em **WAIT** pelo mesmo motivo (volume abaixo da média), com registro encadeado íntegro, reconciliação ok e trilhas íntegras. Tempo: núcleo 2 a 3 ms por ativo; pipeline24j 160 a 260 ms.
- Esse ciclo é anterior à janela e fica **fora** da comparação oficial.
- Ciclo automático das 21:07 UTC (vela das 20:00): rodou sozinho pelo timer, sem hora perdida. Os dois lados decidiram **igual**: BUY em BTC e WAIT em ETH. Tempo: 9 ms no núcleo e 335 ms no pipeline24j.
- **Declarado:** os ciclos de instalação (17/12, das 19:00 às 23:00) ficam fora da contagem, mas a carteira simulada da sombra **segue a partir deles**. A sombra pode entrar na janela já com uma posição em BTC aberta em 17/12. Não zerei a carteira para não mexer no estado depois do congelamento. Divergências causadas por isso aparecem como `carteira_diferente`.

## 5. Resultado histórico (mesmos dados e condições, 24-J)
Em 15.720 horas (01/03/2025 a 15/12/2026, BTC e ETH, sem IA): **0 decisões diferentes** em 31.440 ciclos, e o mesmo resultado nos dois lados: −7,44%, 429 operações fechadas e 30,5% ganhadoras. Tempo: 227,8 ms contra 1,74 ms por ciclo. Avaliações de IA pedidas pelo portão: 4.399 contra 430. Detalhes em `research/fase24/comparacao_24j/COMPARACAO_24J.json`.

## 6. Critério de leitura ao fim dos 30 dias
- **Aprovação técnica do núcleo:** 0 divergências de `implementacao`; nenhuma falha da sombra sem explicação; reconciliação e trilhas íntegras todos os dias.
- Divergências `ia` e `regras_24j` **não reprovam nem aprovam** o núcleo. Elas mostram o que a IA e as correções mudam e vão para o relatório.
- Nada aqui promove estratégia, e nada aqui autoriza substituir a produção. A troca só acontece depois do teste oficial, com autorização do dono (ver `ROLLBACK_PLAN.md`).

## 7. Arquivos
`research/fase24/sombra_nucleo/` (`sombra.py`, `comparar_producao.py`, `infra/`, `test_sombra.py`: 6 testes).
