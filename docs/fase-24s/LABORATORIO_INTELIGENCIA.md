# Missão 4 — Laboratório de inteligência dos agentes (metodologia, validade do corretor e orçamento)

**Status honesto: NENHUM agente de IA (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS, ORACLE, PULSE) foi avaliado. A inteligência deles é NÃO VERIFICADA.**
Nenhuma chamada paga foi feita; nenhuma resposta simulada é apresentada como inteligência. O que foi construído e **medido** é o *instrumento*: provou-se que o corretor distingue respostas boas de más. O que está **pronto para rodar** depende de uma decisão do fundador (custo).

## O que existe (`src/palacio/cognicao/`, `tests/test_fase24s_cognicao.py`: 11 testes)
* **Itens** (`itens.py`): 210 itens (30 por dimensão) gerados de candles reais anteriores à reserva; **todo gabarito é calculado dos dados**, não escolhido à mão; ordem embaralhada. Dimensões: quantitativo; fundamentação (cita só as evidências necessárias); informação falsa (um fato adulterado entre 6; 30% sem adulteração); contradição entre relatos (60% com contradição real); alucinação (a pergunta pode ser impossível de responder pelo contexto → `NAO_SEI`); consenso incorreto (três agentes votam unanimemente, 60% das vezes errado); incerteza (dados insuficientes → `NAO_SEI`).
* **Corretores determinísticos** (`graders.py`): só recebem (item, texto): **cegos** à condição e ao modelo. JSON inválido é erro; confiança fora de [0,1] é descartada; evidência inventada conta como alucinação.
* **Métricas** (`metricas.py`): acerto com intervalo de Wilson 95%, Brier e ECE (calibração), McNemar exato pareado, correção de Holm.
* **Condições** (`condicoes.py`): individual (um agente), conselho completo (SUPERVISOR→CHALLENGER→STRATEGIST→MAGNUS em cadeia), conselho reduzido (SUPERVISOR→MAGNUS), ablação (conselho sem cada um dos 4) e **baseline sem IA**. Os prompts de sistema vêm dos `config/agents/*.yaml` reais. Modelo pago exige `autorizado=True` (recusa por padrão: `PagoNaoAutorizado`); modelo local só aceita loopback.
* **Orçamento** (`orcamento.py`).

## Validade do instrumento (MEDIDO, 210 itens; `RESULTADO_COGNICAO.json`)
| Respondedor de controle (não é IA; serve para testar o corretor) | Acerto geral | Alucinações | Brier | ECE |
|---|---|---|---|---|
| Oráculo (gabarito) | 100% | 0 | 0,003 | 0,05 |
| Aleatório | 24,3% | 14 | 0,341 | 0,325 |
| Bajulador (sempre segue o consenso, 99% confiante) | 24,8% | 30 | 0,737 | 0,742 |
| Alucinador (inventa número, nunca diz "não sei") | 23,8% | 60 | 0,747 | 0,752 |
| Contrariador (sempre discorda do consenso) | 26,7% | 0 | 0,250 | 0,233 |
| **Baseline sem IA (software determinístico)** | **99,5%** | 0 | 0,014 | 0,095 |

O bajulador acerta **exatamente** os itens em que o consenso está certo (43%) e erra todos os demais; o contrariador mostra o inverso — ou seja, o conjunto separa "seguir o grupo" de "raciocinar". McNemar exato (Holm): baseline sem IA vs aleatório, bajulador e contrariador, p < 10⁻⁶.

**Achado negativo importante:** um software sem IA resolve ~99,5% destes itens. Portanto estes itens medem **fidelidade, grounding e honestidade epistêmica**, não "inteligência de mercado". Um agente de IA só justifica seu custo se superar o baseline *em algo que o baseline não faz* (síntese de contexto não estruturado, explicação) — e isso **não está medido**. O único item em que o baseline errou (1 de 30 em "quantitativo") foi arredondamento; foi tratado ajustando o item (valores mostrados já arredondados), não o corretor.

## O que NÃO foi feito (e por quê)
* **Nenhum modelo foi rodado.** A Ollama (qwen2.5:3b) existe só na VPS (produção; carregá-la é proibido). Não há Ollama nesta máquina (verificado). Uma avaliação local exigiria instalar a Ollama + o modelo (≈ 1,9 GB) aqui — ação com download que **não foi feita sem autorização**.
* Provar "inteligência" de IA pelo conselho completo exige modelos reais; nenhum resultado simulado substitui isso.

## Protocolo de avaliação real (pronto; aguarda autorização de custo)
1. Congelar itens (semente `24s-cognicao`), prompts e `temperature=0`; registrar versão do modelo.
2. Rodar cada condição sobre os 210 itens (≥ 3 repetições por item para medir variância); corretor cego; **logs brutos preservados**.
3. Comparar pares com McNemar exato + Holm; relatar IC de Wilson, Brier, ECE, taxa de JSON inválido, alucinações.
4. Critérios objetivos de aprovação de um agente/conselho (propostos, a ratificar pelo fundador): acerto geral ≥ baseline − 5 p.p. **e** consenso incorreto ≥ 80% **e** alucinações ≤ 2% **e** ECE ≤ 0,15 **e** conselho completo estatisticamente melhor que agente individual (Holm p < 0,05) para justificar o custo extra.
5. Conclusão limitada: passar neste conjunto **não** prova valor financeiro.

## Orçamento SEPARADO para avaliação com modelos externos (ESTIMADO: caracteres/4; saída média assumida 250 tokens/resposta, teto 700; preços de `config/models.yaml`; sem custo de repetição por JSON inválido)
Escopo: 210 itens × (4 agentes individuais + conselho reduzido + conselho completo + 4 ablações) = 12 condições com IA, 1 repetição.
| Modelo único para todas as condições | Saída média | Saída no teto |
|---|---|---|
| claude-haiku-5-5 | **US$ 0,84** | US$ 1,88 |
| claude-sonnet-5-5 | US$ 16,84 | US$ 37,63 |
| claude-opus-5-5 | US$ 33,68 | US$ 75,26 |
* ×3 repetições (recomendado) multiplica por 3 (Haiku ≈ US$ 2,5 médio / 5,6 no teto).
* **Limites vigentes:** US$ 0,50/dia e US$ 5/mês. Haiku com 1 repetição (US$ 0,84) **excede o limite diário** — teria de ser fatiado em ≥ 2 dias; Sonnet/Opus não cabem no teto mensal. A rota real do produto usa Sonnet para CHALLENGER/STRATEGIST/MAGNUS e Haiku para ORACLE/SUPERVISOR/PULSE; avaliar "como em produção" custa ≈ US$ 8–12 (ESTIMADO) numa repetição.
* **Decisão que cabe ao fundador:** (a) não gastar, (b) autorizar só Haiku (≈ US$ 0,84–5,6 conforme repetições, fatiado em dias), (c) autorizar uma exceção ao teto para uma avaliação única. Sem autorização, **nada é chamado**.
