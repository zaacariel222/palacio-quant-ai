# M8 Missão 1: auditoria da pesquisa do Grok (reclassificação de cada hipótese)

Branch `claude/m8-pesquisa-grok`. **Aviso de origem:** o texto novo do Grok **não foi entregue** a este pesquisador. Usei como "a pesquisa recebida" a que já está registrada no repositório: `GROK_RESEARCH_HANDOFF.md`, `AUDITORIA_RECOMENDACOES_GROK.md` e `MATRIZ_HIPOTESES_GROK.md`. Se o texto novo contiver itens fora desta lista, eles **não foram auditados**. Sem rede: **nenhuma fonte científica foi aberta nesta rodada**; só cito o que `BIBLIOTECA_CONHECIMENTO.md` e `DIAGNOSTICO_RENTABILIDADE.md` já documentam (com o grau de leitura que eles declaram); o resto é **NÃO VERIFICADO**. Nenhuma citação ou DOI foi inventado.

## Resposta curta
**Nenhuma hipótese é "realmente inédita".** A mais próxima de inédita (TSMOM 30 dias com limiar de +0,5%) é variação de parâmetro de H-LF1 e foi testada: reprovada (`M8_EXPERIMENTO_FILTRO_05.md`). Todo resultado histórico é exploratório (o histórico inteiro já foi consultado); só dados ≥ 2026-12-16 confirmam.

## Classificação
Legenda: JÁ TESTADA, PARCIALMENTE TESTADA, REALMENTE INÉDITA, INVIÁVEL, SEM FUNDAMENTAÇÃO SUFICIENTE.

| # | Hipótese / recomendação | Classe | Arquivo e valor que sustentam |
|---|---|---|---|
| 1 | TSMOM 30 dias long/caixa, BTC e ETH (limiar 0) | JÁ TESTADA | `dados/baixa_frequencia.json` H-LF1: +4 629,9%, queda −49,1%, 219 ops; reprovada no critério 2 (IC95% vs B&H equiv. −2,38 a +11,19 pb/dia; p Holm 0,25) |
| 2 | TSMOM 30 dias com filtro de limiar +0,5% (pedida pelo fundador) | PARCIALMENTE TESTADA → testada agora | só o limiar muda; `dados/m8_filtro05.json`: +3 699,7% líquido, 224 ops (H-LF1: 219), custo −US$ 4 294 (IC −9 630 a +516), REPROVADA |
| 3 | TSMOM + redução de exposição em crises / limiar duro de volatilidade | JÁ TESTADA (equivalente H-LF2); limiar duro: PARCIAL, não rodado de propósito | H-LF2: +1 569,3%, queda −33,9%, exposição 39,0%; reprovada (p Holm 0,457). Limiar duro = outro parâmetro do mesmo mecanismo (`MATRIZ_HIPOTESES_GROK.md` N1) |
| 4 | Controle de volatilidade / alvo de volatilidade (EWMA, HF-2) | JÁ TESTADA (H-LF2); HF-2 PARCIALMENTE TESTADA | HF-2 (`TRES_HIPOTESES_FINANCEIRAS.md`) pré-registrada e nunca executada no histórico; reservada ao protocolo prospectivo. Literatura: Moreira e Muir (2017) [S13] e Bongaerts, Kang e van Dijk (2020) [S14] em `BIBLIOTECA_CONHECIMENTO.md` (resumos lidos; texto integral NÃO lido; resultados divergem entre si) |
| 5 | Rotação lenta BTC/ETH/caixa | JÁ TESTADA | H-LF3: +5 222,0%, queda −55,5%, 70 ops; reprovada (p Holm 0,25). `forca_relativa` da Fase 06: p Holm 0,159 |
| 6 | Permanência em caixa como padrão | JÁ TESTADA | `NAO_OPERAR.md`, `INVESTIGACAO_PREJUIZOS.md` (8 filtros, 0 aprovados), `CAMPEONATO.md` |
| 7 | Momentum ponderado por volume | JÁ TESTADA (formulação nova em M5) | `RENTABILIDADE_M5.md` M5-2: +6 787,4%, reprovada (IC vs B&H equiv. −1,62 a +12,79 pb; p Holm 0,22). Família `volume` da Fase 06: 0/145 |
| 8 | Combinação de sinais descorrelacionados (tendência + reversão) | JÁ TESTADA (M5-3) | +941,0%, 344 ops, REPROVADA (p Holm 0,70); ρ entre sinais ≈ −0,28 |
| 9 | Funding como filtro de crowding (spot) | JÁ TESTADA (M5-4) | +1 402,5% contra +3 621,1% de H-LF1 na mesma janela; bloqueou 10,6% dos dias; REPROVADA |
| 10 | Funding como carry | INVIÁVEL | exige perpétuos (alavancagem/venda a descoberto); projeto é Spot (`AUDITORIA_RECOMENDACOES_GROK.md` §3). Literatura (Schmeling, Schrimpf, Todorov 2023, BIS WP 1087 [S24], resumo lido): futuros, fora do escopo |
| 11 | Regimes de mercado | JÁ TESTADA | Fase 06 `regime`, H-R1 rejeitada (p Holm 1,0); R1/R2/R3 como estratificação diagnóstica |
| 12 | Reversão à média (alta frequência incluída) | JÁ TESTADA; alta frequência INVIÁVEL por custo | Fase 06 `reversao` rejeitada; custo 0,30% ida e volta contra bruto médio −0,068% por operação (`MATRIZ_HIPOTESES_GROK.md` item 13) |
| 13 | Força relativa | JÁ TESTADA | menor p 0,0011 sem correção; 0,159 após Holm |
| 14 | Gestão dinâmica de exposição | JÁ TESTADA | H-LF1/2/3; `campeonato.json` |
| 15 | Redução do número de operações | JÁ TESTADA | `INVESTIGACAO_PREJUIZOS.md`; reduz custo, não cria vantagem bruta. Nota M8: o filtro de 0,5% **não** reduziu operações (224 contra 219) |
| 16 | Sensibilidade de custos (4 cenários) | JÁ TESTADA | `baixa_frequencia.json`; reaplicada em M5 e M8 |
| 17 | Filtros empilhados sobre o TREND atual | JÁ TESTADA e refutada | `INVESTIGACAO_PREJUIZOS.md`: 8 filtros, nenhum aprovado (o próprio Grok concorda) |
| 18 | Ablação de agentes | PARCIALMENTE TESTADA | `dados/baixa_frequencia_agentes.json`: só 4 a 6 vozes de código têm sinal histórico; ORACLE e MAGNUS dependem de IA paga (sem sinal); 7 agentes sem sinal direcional |
| 19 | Comparar com B&H de mesma exposição, controle aleatório de giro, Holm, Sharpe deflacionado | JÁ APLICADA | `bf_analise.py`, `bf_estatistica.py`; fundamentos em Bailey e López de Prado (2014) [S15] (PDF e texto lidos conforme `BIBLIOTECA_CONHECIMENTO.md`) e Harvey, Liu, Zhu (2016) [S18] (resumo lido) |
| 20 | Momentum de série temporal persiste (literatura) | SEM FUNDAMENTAÇÃO SUFICIENTE para BTC/ETH diário aqui | Moskowitz, Ooi, Pedersen (2012) [S01] e Liu e Tsyvinski [S02]: só metadados e resumos lidos pelo projeto, texto integral NÃO lido; S01 é sobre 58 futuros líquidos, não cripto. O próprio histórico do projeto: 0 aprovadas após Holm |
| 21 | Citações do relatório do Grok (Arefev 2026; Howden e Andreev 2026; Huang et al. 2024) | NÃO VERIFICADO (tratar como SEM FUNDAMENTAÇÃO SUFICIENTE até abertura da fonte) | `AUDITORIA_RECOMENDACOES_GROK.md` cabeçalho: não abertas; sem rede nesta rodada; **não repito nem avalio o conteúdo** |
| 22 | "Resultado fora da amostra qualifica candidato" | SEM FUNDAMENTAÇÃO SUFICIENTE | não existe fora da amostra limpo: todo o histórico foi consultado (`AUDITORIA_RECOMENDACOES_GROK.md` §2; `PRE_REGISTRO_M5.md`) |
| 23 | Promover EINSTEIN | SEM FUNDAMENTAÇÃO SUFICIENTE | `CAMPEONATO.md`: +0,47%, IC contém 0, 5 operações |
| 24 | Estimativa de ~10,5 anos para validar | PARCIALMENTE fundamentada | `REVISAO_ESTIMATIVA_10_5_ANOS.md`: aritmética correta sob retornos independentes e Sharpe constante (premissas que cripto viola); limitação, não refutação |
| 25 | Metas de R$ 10 mil/mês com R$ 500 | INVIÁVEL como objetivo realista | aritmética: `GROK_RESEARCH_HANDOFF.md` §6 (capital de equilíbrio) e `AUDITORIA_RECOMENDACOES_GROK.md` §1 ("não é objetivo científico realista") |
| 26 | Dados Binance Vision desde 2018 | JÁ DISPONÍVEL (não é hipótese) | pasta local `dados24u`, 2019-01-01→2026-12-15, fora do git; nenhum download necessário |

## Contagem de testes (Holm e Sharpe deflacionado)
H-LF1/2/3 + Fase 06 (136 declaradas) → N = 145 (`GROK_RESEARCH_HANDOFF.md`); + M5 (3 hipóteses + 6 testes) → 154 (`PRE_REGISTRO_M5.md`); + M8 (2 hipóteses, 3 + 5 testes) → **164**; sensibilidade 300. Nada foi relaxado.

## Conclusões
* **Realmente inédita: nenhuma.** Parcialmente testada e agora rodada: item 2 (reprovada).
* **O que ainda tem valor:** só o teste prospectivo (≥ 2026-12-16) sobre candidatas já congeladas (H-LF1, H-LF2/HF-2); o histórico não confirma nada.
* **O que falta verificar com rede:** abrir as três citações do Grok e, se for o caso, o texto integral de S01/S02. Enquanto isso, nenhuma delas sustenta decisão.
