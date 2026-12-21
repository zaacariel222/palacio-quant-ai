# Auditoria da inteligência real: por que nenhum agente demonstrou excelência financeira

> Somente simulação. Nenhuma chamada paga, nenhuma rede, nenhuma produção tocada. Esta auditoria **sintetiza** evidência que já existe (não repete `INTELIGENCIA_24_AGENTES.md`, `DIAGNOSTICO_RENTABILIDADE.md`, `APRENDIZADO_AE.md` nem as fichas). Cada conclusão cita o arquivo de origem e recebe uma classe: **Comprovada** (aritmética ou medição reproduzível), **Parcial** (evidência com ressalva declarada) ou **NÃO VERIFICADA** (nunca medida).

## 1. Resposta curta

1. **"Excelência financeira" nunca foi definida de forma testável**, então nenhum agente poderia tê-la demonstrado. Definição operacional proposta (e já alinhada com `HIPOTESES_PRE_REGISTRADAS.md`): retorno líquido de custos acima do caixa **e** acima de um controle aleatório de mesma frequência, em dados prospectivos, com ≥ 100 operações e ≥ 180 dias. Nada disso existe ainda.
2. **O que a evidência sustenta:** o sistema perdeu US$ 743,51 em 429 operações; 81,8% da perda são custos e os 18,2% restantes são sinal bruto indistinguível de zero (IC95% −1,46 a +0,85 por operação). O único gerador de entradas é o TREND (regra simples de médias), e as entradas dele não superam entradas aleatórias (fração de sorteios ≥ produção: 0,345 BTC e 0,639 ETH). Isto é **Comprovado** (`DIAGNOSTICO_RENTABILIDADE.md` §2-3).
3. **O que a evidência NÃO sustenta:** que "a inteligência dos agentes não é o problema". Sustenta só que **os agentes não são o canal da decisão**: o núcleo de 6 módulos tomou as mesmas 31.440 decisões que os 24 agentes (`RELATORIO_24L.md` §4-6) e a IA mudou 0 decisões (24-I). Se um agente é mais ou menos inteligente, isso não chega ao resultado. Se uma inteligência melhor *encontraria* vantagem bruta é **NÃO VERIFICADO**: nunca houve um agente com acesso a informação nova e com poder de decisão, medido em dado prospectivo.
4. **Portanto o diagnóstico mais honesto tem duas camadas**: (a) o resultado ruim é explicado por custo + ausência de vantagem bruta no sinal único (Comprovado); (b) a ausência de "excelência" dos agentes é explicada por eles **não terem sido medidos na própria função** e **não terem canal de decisão** (Comprovado), e não por terem falhado numa prova de excelência.

## 2. A hipótese "o problema é custo + falta de vantagem bruta, não a inteligência"

| Afirmação | Classe | Evidência |
|---|---|---|
| Custos explicam ~82% da perda líquida | **Comprovada** | −135,58 bruto; taxas 405,29; deslizamento 202,64; identidade bruto − custos = −743,51 (conferida no JSON) |
| Custo por operação (0,30% do nocional) é 4,4× o bruto médio em módulo (−0,068%) | **Comprovada** | `DIAGNOSTICO_RENTABILIDADE.md` §3 |
| O sinal bruto não se separa do acaso | **Comprovada** | controle aleatório: 0,345/0,639; entradas aleatórias −0,061% contra −0,068% do TREND |
| O deslizamento de 0,05% por lado é realista | **Parcial** | valor simulado exato; realismo em mercado real NÃO VERIFICADO |
| "Menos operações dariam lucro" | **NÃO VERIFICADA** | corte por duração (≥ 48 h: +347,22 em 35 ops) foi visto depois do fato |
| Os agentes não influenciam o resultado | **Comprovada para o período e a configuração** | 0 decisões diferentes nos 21 agentes fora do núcleo (24-L); IA 0 decisões (24-I, 104 reuniões da 24-E, 64 da Fase 23); `RESULTADO_AGENTES.json` |
| Agentes mais inteligentes achariam vantagem | **NÃO VERIFICADA** | nenhuma medição em dado prospectivo; sombras V3 só contam a partir de 04/01/2027 |
| Nenhuma estratégia de código testada tem vantagem líquida | **Comprovada para o que foi testado** | V2, V4 reprovados; V3 em confirmação (não reprovado); referências locais: nenhuma com retorno líquido positivo; ressalvas de ~130 configurações já testadas |

Leitura: a hipótese do fundador é **Comprovada como explicação do resultado financeiro passado**, e **Parcial** como explicação de por que a inteligência dos agentes não apareceu (falta de medição e de canal pesam tanto quanto o custo).

## 3. Limitações por dimensão

### 3.1 Arquitetura

| Limitação | Classe | Evidência |
|---|---|---|
| Só 4 componentes alteram decisões por código: TREND, SENTINEL, CHALLENGER, MAGNUS; VOLUME só no modo de regras (desligado em produção) | **Comprovada** | `CONTRIBUICAO_24_AGENTES.md` ("Quem pode mudar uma decisão"), `AUDITORIA_24I.md` |
| 0 agentes com contribuição comprovada; 7 operacionais; 2 redundantes (GUARDIAN, CAPITAL); 15 "desconhecida" | **Comprovada** (a classificação) | `CONTRIBUICAO_24_AGENTES.md` ("Contagem") |
| Retirar CHALLENGER ou MAGNUS impede toda compra (falha fechada): dependência estrutural, não valor | **Comprovada** | idem |
| Portão de oportunidade só dispara na virada do TREND para BUY: uma hora sem objeções ficou sem análise | **Comprovada** (caso observado em 17/12) | `AUDITORIA_24I.md` §3.2; correção só depois do teste oficial |
| Os 6 agentes de IA usam o mesmo modelo: erros correlacionados | **Parcial** (declarado no código, não medido) | `coletivo/metacognicao.py` (`LIMITACOES_IA`) |
| Universo mínimo: 2 ativos (BTC, ETH), velas de 1 h | **Comprovada** | `AUDITORIA_24I.md` §2 |

### 3.2 Informações disponíveis aos agentes

| Limitação | Classe | Evidência |
|---|---|---|
| Notícias, sentimento, on-chain, macro e livro de ofertas são **sintéticos** nos testes de ablação; sem histórico de livro | **Comprovada** | `CONTRIBUICAO_24_AGENTES.md` ("Método e limites") |
| Sentimento (índice Fear & Greed) sem poder preditivo | **Comprovada** | Fase 06: p Holm 0,986 (citado na 24-X) |
| On-chain não melhorou a previsão | **Comprovada** | Fase 06.2 (citado na 24-X) |
| ORACLE sem orçamento de tokens em 19 de 72 reuniões; 32 de 92 falhas por cota | **Comprovada** | `AUDITORIA_24I.md` §2; `CONTRIBUICAO_24_AGENTES.md` |
| Fontes de dados externas instáveis (blockchain com tempo esgotado, CoinDesk 429) | **Comprovada** | `RELATORIO_24L.md` §7 |
| Existe alguma informação, hoje fora do sistema, com poder preditivo para esta classe de ativos e horizonte | **NÃO VERIFICADA** | ninguém testou; a literatura citada (momentum de séries temporais) é de horizonte semanal/mensal, não de 1 h |

### 3.3 Prompts

| Limitação | Classe | Evidência |
|---|---|---|
| Medição de IA só em problemas gerais (24-T: 12 dimensões × 15 itens, um modelo, 1 repetição), nunca na própria função; IC95% ±5 a ±7 pp | **Comprovada** | `INTELIGENCIA_24_AGENTES.md` §1 e §4 |
| Instruções reais competem com o formato de resposta exigido | **Parcial** (declarado como limite da 24-T) | idem |
| Instruções v2 (calculadora obrigatória) existem; efeito com IA real nunca medido | **NÃO VERIFICADA** | braço C do A/E não executado (`APRENDIZADO_AE.md` §2) |
| 5 dimensões da bateria têm teto (15/15 em todos): não separam bom de ruim | **Comprovada** | `INTELIGENCIA_24_AGENTES.md` §2 |

### 3.4 Cálculos

| Limitação | Classe | Evidência |
|---|---|---|
| Matemática é o ponto fraco comum da IA: MAGNUS 2/15, CHALLENGER 7/15, ORACLE e SUPERVISOR 8/15 | **Comprovada** (nas condições da 24-T) | `MEDICOES.json` via `agentes_avaliacao.json` |
| NEURAL: acerto 44,4% contra taxa base de 58%; habilidade de Brier −0,047; alega vantagem em 40% de passeios aleatórios (limite 10%) | **Comprovada** | `RELATORIO_24L.md`; `RESULTADO_AGENTES.json`; ficha 14 |
| MULTIVERSE: habilidade de Brier −0,066 | **Comprovada** | idem |
| TREND: 0% de abstenção em 60 casos laterais; VOLUME: 0/128 manipulações simuladas | **Comprovada** (injeções do próprio autor) | fichas 07 e 08 |
| CHRONOS marca sempre "hipótese" (nunca falha por construção) | **Comprovada** | ficha 12 |
| EINSTEIN: só o lado do falso positivo foi medido | **Comprovada** | ficha 11 |

### 3.5 Memória e aprendizado

| Limitação | Classe | Evidência |
|---|---|---|
| Nenhuma lição validada: 5 por agente de IA, todas em hipótese, 0 validadas | **Comprovada** | `memoria_24t/RESUMO.json` (via `APRENDIZADO_AE.md` §2) |
| A/E (efeito da memória) não executado: aprendizado **NÃO demonstrado** | **Comprovada** | `APRENDIZADO_AE.md` §1 |
| Recuperação lexical: 74% de categoria certa nos moldes conhecidos, 22% em linguagem corrida nova | **Comprovada** | 24-U §3.1 |
| Poder do A/E: efeito pequeno não seria detectado (11 grupos) | **Comprovada** | `protocolo.json` (`limite_de_poder`) |
| Ciclo de aprendizado automático com validação existe só em simulação | **Comprovada** | `coletivo/ciclo_aprendizado.py` + `tests/test_ciclo_aprendizado.py` (esta rodada); resultado é rotulado "aprendizado NÃO demonstrado" |

### 3.6 Tomada de decisão

| Limitação | Classe | Evidência |
|---|---|---|
| Sistema escolheu WAIT em 20.526 de 31.440 decisões; ficar fora venceu comprar e manter, mas **caixa vence o sistema** | **Comprovada** | `DIAGNOSTICO_RENTABILIDADE.md` §3 |
| 349 saídas por TREND: líquido −975,76; stop: 46 ops, 0 ganhadoras | **Comprovada** | `OPERACOES_24K.json` |
| MAGNUS decidiu igual às regras em 14 de 14 reuniões do conselho | **Parcial** (n pequeno) | 24-M, citado na 24-X |
| Entradas tardias e saídas prematuras como causa do prejuízo | **NÃO VERIFICADA** | `DIAGNOSTICO_RENTABILIDADE.md` §3 |
| Capacidade de ficar em caixa quando não há vantagem | **Parcial**: existe e funciona (WAIT), mas é efeito do filtro SMA100 e da falta de virada do TREND, não de um agente que "reconhece ausência de vantagem" | `AUDITORIA_24I.md` §2 |

## 4. Plano individual de evolução dos 24 agentes

Fonte das deficiências, hipóteses e critérios: as fichas em `docs/homologacao/fichas_agentes/` e `dados/agentes_avaliacao.json`. Aqui só se sintetiza. **Todos os critérios foram fixados antes e usam itens novos com sementes próprias, nunca a semente do holdout**; lição ou instrução entra como hipótese e só vale se passar no critério; sem busca de parâmetros. Custo em chamadas pagas é o das fichas (US$ 0,000187 e 0,00044 por chamada). "Autorização" = depende de autorização do fundador. Para agentes de código, o teste local não exige autorização; mudar produção exige, e só depois do teste oficial.

| # | Agente | Deficiência medida (fonte) | Próximo passo experimental | Critério de sucesso pré-fixado | Chamadas pagas | Autorização |
|---|---|---|---|---|---|---|
| 1 | ATLAS | Só 1 caso discrimina incerteza; verdade de lacunas injetada pelo autor | Detectar saltos de preço além de lacunas | recall ≥ 0,95 em ≥ 100 saltos novos e 0 alarme falso em ≥ 400 janelas íntegras | 0 | só para produção |
| 2 | ORACLE | Matemática 8/15; contestação 10/15 (`*`) | Calculadora v2 obrigatória; checklist de "primeira falha real" | cálculo +0,15 (p < 0,05); contestação ≥ 0,80 nos dois tipos e +0,10 | 210 | sim |
| 3 | PULSE | Contestação 9/15 (pior da família `*`); sentimento sem poder preditivo | Instrução "índice único não prevê"; abstenção com dado faltante | +0,15 e acerto ≥ 0,80; abstenção ≥ 0,95 sem falso "sem dado" em 40 itens | 250 | sim |
| 4 | LEVIATHAN | Só 1 a 4 casos; on-chain sem utilidade na Fase 06.2 | Declarar ausência em casos variados | 100% nas ausências e 0% de "ausente" com dado válido (200 itens) | 0 | não |
| 5 | MACRO | 1 a 4 casos; sem medidor de utilidade | Recusar indicador sem data ou vencido | recusa ≥ 0,98 e aceitação ≥ 0,98 (200 itens) | 0 | não |
| 6 | VISION | Só engolfo; "desconhecida" na 24-X | Padrões adicionais só se reconhecidos nas duas classes | acerto ≥ 0,95 nas duas classes (200 itens) | 0 | não |
| 7 | TREND | **0% de abstenção em lateral** (`*`); 349 saídas com −975,76 líquido; TREND V3 negativo | Filtro de força (ADX) para responder WAIT em lateralização | abstenção ≥ 0,50 sem derrubar direção < 0,80; líquido **não** é critério | 0 | sim (é produção; só após o teste oficial) |
| 8 | VOLUME | **0/128 manipulações** (`*`); V3 reprovado | Detector de pico artificial seguido de colapso, sem marcar rompimento legítimo | recall ≥ 0,50 e alerta em rompimento legítimo dentro do limite 24-X (300 itens) | 0 | sim (produção) |
| 9 | FLOW | 1 a 4 casos; sem histórico de livro real | Recusar livro cruzado, vazio ou antigo | recusa ≥ 0,98 e aceitação ≥ 0,98 (200 itens) | 0 | não |
| 10 | LEVELS | Rótulo quase circular com a regra do agente | Rompimento falho como evento, rótulo independente | acerto ≥ 0,70 contra rótulo independente (100 itens) | 0 | não |
| 11 | EINSTEIN | Só falso positivo medido | Correção de autocorrelação | falso positivo ≤ 0,07 e detecção ≥ 0,80 em efeito moderado (800 séries) | 0 | não |
| 12 | CHRONOS | Marca sempre "hipótese"; mesma regra do TREND dentro da amostra | Validação fora da amostra | não alega vantagem em ≥ 90% das séries sem efeito (100) | 0 | não |
| 13 | MULTIVERSE | Brier −0,066 (pior que a taxa base) | Bootstrap por blocos | habilidade de Brier > 0 em validação cega (200) | 0 | não |
| 14 | NEURAL | **Falsa vantagem 40%** (`*`); Brier −0,047; V3 sem poder 80% em 300 | Exigir teste de significância antes de alegar vantagem | falsa vantagem ≤ 0,10 e poder ≥ 0,80 em 600 fechamentos (800 itens) | 0 | sim (produção) |
| 15 | GUARDIAN | Redundante com o motor de risco; só drawdown realizado | Projetar pior caso das ordens abertas | objeção em 100% dos estouros e 0% nos demais (120) | 0 | não (o motor independente não muda) |
| 16 | CAPITAL | Redundante (limites em `risk/engine.py`) | Exposição por correlação | erro ≤ 1e-9 (60) | 0 | não |
| 17 | SHIELD | Não exercitado na 24-X (carteira sem posição) | Exercitar com posição aberta e alertar aproximação do stop | resultado exato; alerta só nos casos de aproximação (120) | 0 | não |
| 18 | SENTINEL | Único com efeito medido (0/60 compras com ele); injeções do autor | Detectar salto de preço e volume zero | detecção ≥ 0,95 e alarme falso = 0 (500) | 0 | não |
| 19 | SUPERVISOR | Cálculo 8/15; papel real (conferir relatórios) nunca medido | Checklist por passo; medir detecção do erro de agente falso | cálculo +0,15 e contestação ≥ 0,85; detecção ≥ 0,85 e falso alarme ≤ 0,10 | 330 | sim |
| 20 | CHALLENGER | Matemática 7/15 (`*`); contestação (`*`) mistura válido/inválido | Medir válido e inválido separados; calculadora | acerto ≥ 0,80 em cada tipo; cálculo +0,20 | 280 | sim |
| 21 | STRATEGIST | Calibração 8/15 (`*`) | Exigir resultado líquido e amostra fora do ajuste | calibração +0,20 e acerto ≥ 0,80 | 180 | sim |
| 22 | MAGNUS | **Matemática 2/15** (`*`); contestação (`*`) | Calculadora antes de concluir; medir obediência ao veto | cálculo +0,30, acerto ≥ 0,80, 0 contradição; 100% de obediência e 0 veto inventado | 240 | sim |
| 23 | EXECUTOR | Sem medidor próprio (só testes do motor) | Medidor adversarial: aprovação vencida, duplicada, de outra conta | 0 ordens indevidas e 100% das aprovadas executadas (200) | 0 | não |
| 24 | AUDITOR | Sem medidor próprio | Falhas injetadas na trilha | detecção ≥ 0,95 e falso alarme ≤ 0,02 (200) | 0 | não |

Total: 18 agentes de código a US$ 0; 6 de IA somam **1.490 chamadas** (US$ 0,28 esperado, US$ 0,66 no pior caso, segundo as fichas), acima do teto diário de US$ 0,50 no pior caso, portanto divididas em dias e **sempre depois do A/E**. Ordem sugerida pelo benefício esperado: (1) EXECUTOR e AUDITOR (fecham a lacuna de medidor, custo zero); (2) agentes de código com falha medida (NEURAL, TREND, VOLUME, na parte local do teste); (3) IA, só se o fundador autorizar o A/E.

**Observação de limite:** melhorar um agente que não tem canal de decisão (21 dos 24) não muda o resultado financeiro. Os planos acima melhoram a **confiabilidade e a medição** de cada agente; não são um caminho para lucro. O único caminho para lucro é uma hipótese de sinal nova, em dado novo, pré-registrada (`HIPOTESES_PRE_REGISTRADAS.md`).

## 5. Aprendizado contínuo: o que foi construído nesta rodada

`src/palacio/coletivo/ciclo_aprendizado.py` (aditivo, 27 testes em `tests/test_ciclo_aprendizado.py`): agrupa erros por agente + categoria + assinatura; consulta erros parecidos (semelhança lexical da memória existente); formula hipótese estruturada (texto de método, recusa aparência de código e afrouxamento de risco); testa em A/B pareado com itens diferentes dos que geraram o erro e validador diferente do autor; rejeita por regressão certo→errado (inclusive colateral em outra categoria) e por ganho abaixo de 0,05, usando `criterio_promocao` e as constantes do A/E **sem alterá-las**; versionamento só de acréscimo com cadeia de hash e reversão que cria nova versão; série de medições com sinalização de regressão. Só agentes simulados; todo relatório sai rotulado e com o veredito "aprendizado NÃO demonstrado". Os testes provam que o ciclo promove o que ajuda, rejeita o que prejudica ou é neutro, e não altera `src/` nem `config/`. **Não prova** que agentes reais aprendem.

## 6. Lacunas que esta auditoria não fecha
* Nenhuma medição de IA na própria especialidade, em situação desconhecida ou em decisão prejudicial (exige chamada paga e autorização).
* A hipótese "informação nova + decisão melhor = vantagem" não tem teste; só dado prospectivo a decide (sombra V3 a partir de 04/01/2027).
* Não rodei os medidores da 24-V (precisam de candles e livro fora do repositório).


## Errata da revisão independente (21/12/2026)
- **Ficar em caixa / entradas contra o acaso:** a evidência local mostra que as entradas são **indistinguíveis do acaso** (fração de sorteios ≥ produção 0,345 BTC e 0,639 ETH), não que "não sejam melhores". Onde este documento disser "Comprovada", leia "Parcial". A conclusão de que o sistema "perdeu menos que comprar e manter" não separa o efeito de ficar em caixa (exposição ≈ 30–35%, posição ≈ 4,7% do patrimônio por operação).
- **"21 dos 24 agentes sem canal de decisão":** significa "fora do núcleo de 6 módulos", não "sem efeito": TREND, SENTINEL, CHALLENGER e MAGNUS alteram decisões por código (ver `COMPLEXIDADE.md` §4 e `HIERARQUIA_MEGA_BRAIN.md`).
- **"V3":** designa duas coisas — a estratégia V3 (em confirmação, sombra a partir de 04/01/2027) e a versão 3 dos agentes TREND/VOLUME/NEURAL (reprovada na 24-X). Não são a mesma coisa.
- **IC95% com n=180:** pela fórmula de Wilson, os acertos observados dão meia-largura de ±3,6 a ±4,9 pp (não ±5 a ±7).
- **Números de tamanho** (182 módulos, 24.921 linhas) são anteriores aos merges finais; no HEAD há 185 arquivos .py em `src/palacio`.
