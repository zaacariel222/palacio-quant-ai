# Fase 06.3 — Reestruturação funcional e operação contínua: relatório executivo

Data: 14/12/2026.

| Repositório | Branch | Último commit |
|---|---|---|
| Backend | `research/fase-06-3` | ver `git log` (a partir de b188f0d) |
| Site | `research/fase-06-3` | `be5c236` |

Somente simulação. Nenhuma operação financeira real, nenhuma contratação, nenhuma API paga, nenhuma alteração da `main`, nenhuma redução de proteção oficial e nenhuma promoção automática de estratégia.

## Resumo em 10 linhas

1. **Preservação:** os dados prospectivos que estavam em pasta temporária foram exportados para fora dela, com manifesto, hashes e verificação de integridade do SQLite. Foram restaurados em uma pasta independente e conferidos. Falta **você copiar o pacote para fora do computador**.
2. **SENTINEL:** o HALT de 31% vinha de lacunas **históricas** da corretora dentro da janela de 499 candles. A classificação proporcional perde menos que a original nos 4 casos testados, sem HALT histórico e sem bloquear saídas. **O sistema continua negativo.** Ela não está ativada: a decisão é sua.
3. **Seis agentes:** já existiam no backend. O "sem implementação" da 06.2 valia só para o site. Agora têm:
   - fontes monitoradas: latência, sucesso, SHA-256 de cada resposta e estado verdadeiro;
   - calendário do FOMC no MACRO e taxas da rede no LEVIATHAN;
   - qualidade de dados no ATLAS;
   - avisos dos resultados negativos no PULSE e no NEURAL;
   - rotas de consulta e 10 testes. A CI passou sem pular testes.
4. **MULTIVERSE:** é quase o momento reescrito (correlação de postos de −0,95 a −0,975). Sobra uma informação residual pequena. Reclassificado como **redundante** para direção. Função alternativa proposta: intervalo de risco, que não supera uma volatilidade simples. VOLUME e EINSTEIN continuam sem valor demonstrado.
5. **Custos:** a regra diária 20/50 reduz os custos de 190–260% para 3–7% do capital e tem o maior Sharpe nos 4 casos. Mesmo assim, o **timing não é significativo** (p de Holm de 0,24 a 1,0), e o ganho vem principalmente da valorização do ativo. A permanência mínima na regra rápida de 1 h **piora** o resultado.
6. **Trabalhador 24/7:** endurecido e testado, com 22 testes:
   - instância única, consumo limitado e alertas;
   - log rotativo, verificação de saúde, vigia e backup com retenção;
   - Docker Compose e guia da VPS prontos, **não implantados**.

   Hoje ainda depende deste computador.
7. **Teste prospectivo:** 2 previsões originais preservadas, intactas, e mais as novas registradas a cada hora em que o trabalhador roda. Relatórios de 24 h a 90 dias, incluindo 72 h. **Nenhum horizonte transcorreu**, então não há resultado.
8. **Escritório 3D e painel:** contratos da ficha (todos os campos pedidos) e do painel administrativo implementados no backend e tipados no site. O modo Demonstração não chama o backend. A interface não foi alterada.
9. **Repositórios:** são 2 repositórios e 3 cópias locais (não "três repositórios").
   - Há dois sistemas de agentes paralelos (site e backend).
   - A branch do proprietário escreve em `src/palacio` sem CI.
   - Uma falha anterior no teste 3D do site.
   - Plano de 7 PRs sem tocar na main.
10. **Nenhuma estratégia aprovada.** Nenhuma promessa de rentabilidade.

## 01 — SENTINEL

Detalhes em `SENTINEL_REVIEW.md`.

| Caso | Original (USDT) | v2 sem confirmação | v2 com confirmação |
|---|---|---|---|
| BTC 2018–2021 | −474,7 (9.604 h de HALT) | −352,6 (0 h de HALT) | −580,5 |
| ETH 2018–2021 | −200,2 | −144,7 | −733,1 |
| BTC 2022–2026 | −418,6 (498 h de HALT) | −347,9 | −394,6 |
| ETH 2022–2026 | −722,2 | −652,0 | −751,6 |

## 02 — Agentes

Ver `AGENTS_FUNCTIONAL_STATUS.md`.

Na consulta real de 14/12, 7 das 9 fontes estavam conectadas:
- CoinDesk respondeu HTTP 429;
- Cointelegraph teve falha de DNS.

Os agentes afetados devolvem `sem_dados` em vez de inventar.

## 03 — Reavaliação

| Agente | Situação | Decisão |
|---|---|---|
| MULTIVERSE | Redundante para direção | Função de risco experimental |
| VOLUME | Inconclusivo | Sem peso |
| EINSTEIN | Inconclusivo | Só como volatilidade, se continuar |
| SENTINEL | Proteção reformulada | Proposta, não ativada |

Os 24 mantêm a identidade visual.

## 04 — Custos e frequência

Arquivo `research/fase063/custos_frequencia.py`. Resultados em `research/fase063/results/custos_frequencia.json`. Mesmo capital, custos, datas e execução. Controles aleatórios com as mesmas durações.

| Estratégia (Sharpe) | BTC 18–21 | BTC 22–26 | ETH 18–21 | ETH 22–26 | Custos (% do capital, 22–26) |
|---|---|---|---|---|---|
| Diária 20/50 | **1,43** | **0,32** | **1,34** | **0,34** | 6,6 / 5,5 |
| Comprar e manter | 1,14 | 0,26 | 1,11 | 0,07 | 0 |
| 4 h 20/50 | 0,94 | 0,25 | 1,16 | −0,09 | 37 / 39 |
| Diária 50/200 | 0,98 | 0,17 | 1,22 | −0,15 | 1,7 |
| Aproximação da atual (1 h 10/30) | 0,56 | −0,86 | 0,69 | −0,79 | 260 / 260 |
| 1 h 10/30 + mínimo de 24 h / 72 h / 7 d | 0,14 / 0,62 / 0,15 | −0,63 / −0,59 / −0,33 | 0,07 / 0,22 / 0,24 | −0,63 / −0,41 / −0,24 | 192 / 80 / 37 |
| Caixa | — | — | — | — | 0 |

Na decomposição, a maior parte do bruto de toda estratégia comprada vem da **valorização do ativo** (exposição média × comprar e manter). O timing da diária 20/50 é positivo, mas não é significativo: p de Holm 0,46 / 1,0 / 0,24 / 1,0. O controle aleatório com as mesmas durações supera a diária 20/50 em 9% a 47% das execuções.

**Conclusão:** operar menos reduz muito o custo. Não há evidência de que a decisão em si tenha qualidade. O limite financeiro oficial não foi alterado.

## 05 — Trabalhador

Ver `CONTINUOUS_WORKER.md`, `VPS_INSTALLATION_GUIDE.md` e `BACKUP_AND_RECOVERY.md`.

## 06 — Teste prospectivo

Ver `FORWARD_TESTING_STATUS.md`.

## 07 e 08 — 3D e painel

Ver `FRONTEND_3D_CONTRACTS.md`.

## 09 — Repositórios

Ver `REPOSITORY_INTEGRATION_PLAN.md`.

## 10 — Checklist manual

Ver `OWNER_MANUAL_CHECKLIST.md`.

## Testes

| Conjunto | Resultado |
|---|---|
| Backend (`tests/`) | 102 passam e 12 são pulados localmente (sem FastAPI, PostgreSQL e Redis). Na **CI**, todos passam sem pulos, nos 4 commits verificados. |
| Pesquisa do backend (`research/fase06`, `fase061`, `fase062`, `fase063`) | 52 passam e 1 é pulado |
| Site | 78 testes: 77 passam e 1 falha **anterior** (`world.test.ts`, 3D, não alterado). `tsc` ok. |
