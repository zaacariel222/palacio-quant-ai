# Auditoria das recomendações do relatório independente (Grok, 21/12/2026)

Branch experimental `claude/hml-baixa-frequencia`. Nenhum resultado foi calculado antes deste documento e do pré-registro
(`PRE_REGISTRO_BAIXA_FREQUENCIA.md`). Fontes internas conferidas: `research/fase06/{PRE_REGISTRO,RELATORIO_EXECUTIVO}.md`,
`research/fase062/RANKING.md`, `research/fase24/conclusao_24x/*`, `docs/homologacao/{DIAGNOSTICO_RENTABILIDADE,CAMPEONATO,INVESTIGACAO_PREJUIZOS}.md`.
As citações bibliográficas do relatório do Grok (Arefev 2026, Howden & Andreev 2026, Huang et al. 2024) **não foram abertas por mim**: NÃO VERIFICADO.

## 1. O que já foi testado (não repetir como se fosse novo)

| Sugestão do Grok | Já testado? | Onde / resultado | Decisão |
|---|---|---|---|
| Momentum de série temporal, long/caixa, BTC e ETH | **Sim, família inteira** | Fase 06: `momentum` com L = 20, 60, 120, tempos 1 h/4 h/1 d, BTC/ETH (+6 ativos na 06.2), desenvolvimento 2022-01→2026-12 e holdout 2018-07→2021-12 (usado uma vez, commit 50499eb). Após Holm: nenhuma aprovada; 06.2 `momentum 60 1d ETH` rejeitada. L = 30 **não** estava na grade | Rodar L = 30 como referência **exploratória** (ver §3). Não é confirmatória: o histórico inteiro já foi consultado |
| Controle de volatilidade / exposição ajustada | Parcialmente | `docs/fase-24u` e `conclusao_24x/RELATORIO_TREND_V3.md` usam dimensionamento/risco; nenhuma variante diária BTC+ETH de alvo de volatilidade foi pré-registrada | Testar como **redução de risco**, não como alfa |
| Rotação lenta entre BTC/ETH/caixa | Sim, em parte | Fase 06 `forca_relativa` (diário, a cada 7 dias, k ativos de maior retorno em 60 dias): menor p sem correção 0,0011, **após Holm 0,159**; 06.2 rejeitada | Testar variante pré-declarada e com histerese; exploratório |
| Permanência em caixa como padrão | Sim | V3 e `NAO_OPERAR.md`: nenhum filtro superou o caixa; caixa é a referência de todos os documentos | Mantém-se como referência obrigatória |
| Filtros empilhados sobre o TREND atual | Sim e **refutado** | `INVESTIGACAO_PREJUIZOS.md`: 8 filtros, nenhum aprovado; `CAMPEONATO.md`: aprimorados abaixo do caixa | Abandonado (acordo com o Grok) |
| Reversão à média de alta frequência | Sim | Fase 06 (`reversao`), rejeitada | Abandonado |
| Funding como carry | **Não testado e fora de escopo** | Exige futuros perpétuos (alavancagem/venda a descoberto) | Rejeitado nesta fase: o projeto é Spot, sem alavancagem e sem venda a descoberto |
| EINSTEIN com N = 5 não deve ser promovido | Concordo | `CAMPEONATO.md` (+0,47%, IC contém 0); investigação em andamento | Aceita |
| Estimativa de 10,5 anos pressupõe estabilidade | Concordo em parte | A conta assume retornos independentes e Sharpe constante; ver revisão dedicada | Aceita como limitação |
| Dados Binance Vision desde 2018 | **Já existem localmente** | Pasta local `dados24u` (diário, 8 ativos, 2019-01-01 → 2026-12-15, fora do git) | Nenhum download é necessário |
| Metas de R$ 10 mil/mês com R$ 500 | Aritmética correta | — | Aceita: não é objetivo científico realista |

## 2. Períodos já examinados (todos)

* Desenvolvimento 2022-01 → 2026-12 (Fase 06 em diante) e holdout retroativo 2018-07 → 2021-12 (uso único, commit 50499eb); a Fase 06.1 declara: "todo o histórico disponível já foi consultado; nenhum resultado histórico é confirmatório".
* Consequência: **qualquer resultado desta rodada no histórico é exploratório**. O conjunto reservado é o período ≥ 2026-12-16 (nunca lido) e a semente `24t-HOLDOUT` (nunca gerada). Ambos continuam intocados e fora do código desta branch (corte duro no leitor de dados).
* Dados do laboratório de 24-T/24-U (sombras V3, teste oficial 16/12→15/01/2027) **não** são usados.

## 3. Recomendações aceitas e rejeitadas

Aceitas (como hipóteses de laboratório, exploratórias): TSMOM diário 30 dias long/caixa; alvo de volatilidade como controle de risco; rotação lenta BTC/ETH/caixa; ablação de agentes; análise de sensibilidade de custos; comparação com buy-and-hold de mesma exposição.
Rejeitadas: funding/carry (fora de escopo Spot); qualquer giro alto; empilhar filtros sobre o TREND; promover EINSTEIN.
Observação crítica: o relatório do Grok afirma que um "resultado fora da amostra" qualifica um candidato. Aqui **não existe fora da amostra limpo** (todo o histórico foi consultado). Um candidato só pode sair como "candidato a teste prospectivo", nunca como aprovado.
