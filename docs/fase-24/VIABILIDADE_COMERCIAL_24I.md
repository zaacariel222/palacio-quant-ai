# Fase 24-I — Viabilidade comercial (sem operar dinheiro de terceiros e sem prometer rentabilidade)

**Resumo:**
- O que o PALÁCIO já tem de **comprovado** não é uma estratégia lucrativa (não há nenhuma). É a **infraestrutura de pesquisa honesta**:
  - dados verificados (0 divergências em 666 candles);
  - motor de backtest auditado por um segundo motor independente;
  - pré-registro;
  - testes estatísticos com correção para múltiplas comparações;
  - registro encadeado por hash;
  - monitoramento de mercado em tempo real.
- Um produto viável deve **vender essas ferramentas**, não resultados.
- Com o custo fixo atual (~R$ 162 por mês), o empate exige poucos assinantes. O risco principal é **regulatório e de posicionamento**, não de custo.

> Este documento é um estudo, não um plano de lançamento. Lançar, cobrar ou publicar qualquer coisa exige decisão e autorização do dono. Referências legais precisam de revisão por profissional habilitado antes de qualquer uso comercial.

## 1. Ativos que já existem (comprovados neste projeto)
| Ativo | Evidência |
|---|---|
| Coleta e verificação de dados de mercado | 24-A: 666 candles de produção conferidos com a fonte, 0 divergências |
| Reuniões de agentes com dossiê auditável | 104 reuniões registradas, encadeadas por hash, com custo medido |
| Motor de backtest auditado | 24-F: dois motores independentes, 21 testes com resultado conhecido |
| Condições de mercado causais | 24-G: 8 condições com teste de perturbação do futuro |
| Laboratório com pré-registro e correção estatística | 24-C: Holm, Sharpe deflacionado, bootstrap, confirmação de uso único |
| Central e alertas por Telegram | Fases 20–24 em produção (Telegram sem permissão de compra, venda ou saque) |
| Custo de IA por relatório | 24-E: ~US$ 0,0005 por resumo com modelo pequeno |

## 2. Produtos possíveis
Ordenados do menor para o maior risco regulatório e operacional.

| Produto | O que entrega | O que já existe | O que falta | Risco de posicionamento |
|---|---|---|---|---|
| **Laboratório quantitativo (SaaS)** | O usuário testa as **próprias** ideias com pré-registro, custos realistas, motor auditado e correções estatísticas | Motor, testes, relatórios | Interface para definir regras sem código, isolamento por usuário, fila de execução | Baixo: ferramenta, não recomendação |
| **Monitoramento de ativos** | Painel do mercado: amplitude, regime, liquidez, correlação, risco sistêmico | Módulo 24-G, coleta de dados | Painel multiusuário, histórico | Baixo, se for descritivo |
| **Alertas personalizados** | O usuário define condições (ex.: "amplitude abaixo de 40%", "pico de volume em X") e recebe no Telegram | Telegram somente-leitura, condições | Regras por usuário, limites de envio | Baixo, se o usuário define a regra |
| **Relatórios automatizados** | Resumo diário ou semanal do mercado, determinístico com IA opcional | Dossiês, ORACLE e PULSE | Modelo de texto fixo, envio | Médio: o texto não pode virar recomendação |
| **Carteiras simuladas** | Carteiras virtuais do próprio usuário, com custos reais e registro imutável | Protocolo da Arena (24-D) | Contas virtuais por usuário | Baixo, com aviso claro de simulação |
| **Análise de risco** | Queda máxima, volatilidade, correlação e exposição de uma carteira **informada pelo usuário** | Métricas do motor | Importação de carteira | Médio: pode resvalar para consultoria personalizada |
| **Terminal de inteligência de mercado** | Todos os itens acima num só lugar | Partes | Integração e interface | Depende do conteúdo |

**Não recomendado:** sinais de compra e venda, "robô lucrativo", gestão de carteira de terceiros, cópia de operações. Além do risco regulatório, **não há evidência de vantagem** (24-B, 24-C, 24-F, 24-G).

## 3. Diferenciais possíveis (verificáveis)
1. **Honestidade estatística como produto.** Pré-registro, confirmação de uso único, correção para múltiplas comparações e publicação dos fracassos. A maioria das ferramentas de backtest facilita o sobreajuste; esta o mede e o bloqueia.
2. **Motor auditado por um segundo motor**, com casos de resultado conhecido públicos.
3. **Universo pontual**, sem viés de sobrevivência (corrigido no V3).
4. **Registro encadeado por hash**: resultados que não podem ser reescritos depois.
5. **Custo baixo de IA**: a IA é opcional e limitada; o núcleo é determinístico (24-E).

## 4. Custo por usuário
| Componente | Custo | Natureza |
|---|---|---|
| VPS + domínio | R$ 136,75/mês (medido) | Fixo; capacidade por usuário **ainda não medida**: precisa de teste de carga |
| Dados de mercado | 0 (API pública da Binance) | Fixo; os termos de uso da fonte para uso comercial precisam ser verificados |
| IA para resumo personalizado | ~US$ 0,0005 por resumo (medido, modelo pequeno); 1 por dia ≈ US$ 0,015 por usuário por mês | Variável |
| IA para resumo compartilhado | ~US$ 0,015/mês no total | Fixo |
| Telegram | 0 | — |
| Laboratório (CPU) | Medido na VPS atual com 1,5 vCPU: desenvolvimento V2 ≈ 6 min, confirmação V2 ≈ 10 min, estudo 24-G ≈ 30 min (314 ativos) | Variável; limitaria usuários simultâneos sem fila |

**Empate de custo** com o custo fixo atual de cerca de R$ 162 por mês (com IA no teto):

| Preço mensal hipotético | Assinantes necessários |
|---|---|
| R$ 19 | 9 |
| R$ 49 | 4 |
| R$ 99 | 2 |

Não incluem impostos, meio de pagamento, suporte, nem o tempo do dono. Os preços são **hipóteses**; não houve pesquisa de mercado nem de disposição a pagar.

## 5. Funcionalidades mínimas para um primeiro produto (laboratório + monitoramento + alertas)
1. Cadastro e autenticação por usuário, com isolamento de dados (LGPD).
2. Editor de regras sem código (entrada, saída, filtros), limitado às famílias do motor.
3. Fila de backtests com limite por plano.
4. Relatório padronizado: critérios, custos, testes, sobreajuste e aviso de que dados já vistos não confirmam nada.
5. Painel de condições de mercado e alertas configuráveis no Telegram.
6. Termos de uso, política de privacidade e avisos de risco **revisados por advogado**.

## 6. Exigências regulatórias a verificar (Brasil). Requer revisão jurídica
- **Recomendação de investimento:** a atividade de analista de valores mobiliários é regulada pela CVM (Resolução CVM 20/2021) e a de consultoria pela Resolução CVM 19/2021. Produtos que emitem recomendações personalizadas podem exigir credenciamento. Ferramentas em que **o usuário define as próprias regras** tendem a ficar fora disso, mas é preciso parecer jurídico.
- **Criptoativos:** a Lei 14.478/2022 (marco legal dos ativos virtuais) e a regulamentação do Banco Central sobre prestadores de serviços de ativos virtuais tratam de quem **intermedeia ou custodia**. Um produto que não intermedeia, não custodia e não executa ordens para terceiros tende a ficar fora, mas é preciso confirmar o texto vigente. Alguns criptoativos podem ser valores mobiliários (Parecer de Orientação CVM 40/2022).
- **Proteção de dados:** LGPD (Lei 13.709/2018) para dados de cadastro e de carteira.
- **Consumidor:** Código de Defesa do Consumidor para assinaturas (direito de arrependimento em compras online e clareza de oferta).
- **Publicidade:** nenhuma comunicação pode sugerir rentabilidade. Isso coincide com as regras permanentes do projeto.
- **Dados de terceiros:** verificar os termos de uso da API pública da Binance para redistribuição comercial.

## 7. Riscos
| Risco | Mitigação |
|---|---|
| O produto ser percebido como sinal de investimento | Vender só ferramentas configuradas pelo usuário; avisos; revisão jurídica |
| Termos da fonte de dados proibirem uso comercial | Verificar antes; fonte alternativa paga só com autorização do dono |
| Capacidade da VPS | Teste de carga antes de abrir; fila |
| Dependência de um único fornecedor (VPS expira em 14/01/2027) | Renovação pelo dono; backups já existentes |
| Usuário confundir simulação com resultado real | Marcação permanente de "simulação" e de "dados já examinados" |

## 8. Pendências (decisões do dono)
1. Escolher se vale perseguir um produto e qual (sugestão: **laboratório + monitoramento + alertas**, nessa ordem).
2. Consulta jurídica antes de qualquer cobrança.
3. Autorizar ou não um teste de carga na VPS (sem custo novo).
4. Nenhuma implantação pública sem autorização.

Nada neste documento é promessa de receita ou de rentabilidade.
