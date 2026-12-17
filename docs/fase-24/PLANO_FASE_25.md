# Plano objetivo de conclusão do Projeto S (preparação da Fase 25)

> A Fase 25 começa só depois de 15/01/2027. Este plano não inicia o V5 nem cria agentes. O teste oficial e o V3 seguem intactos.

## 1. Funcionalidades concluídas (com evidência)
- **Operação simulada:** ciclo horário BTC/ETH com 24 agentes, conselho com portão de oportunidade (Fase 23), atas e dossiê completos. Teste oficial de 30 dias em andamento desde 16/12: 72 reuniões em 36 h, 0 ordens, IA dentro do limite.
- **Proteções:**
  - motor de risco independente e travas de código;
  - limites de IA de US$ 0,50 por dia e US$ 5 por mês, verificados (o ORACLE foi bloqueado pelo orçamento 19 vezes);
  - dinheiro real desligado;
  - MFA na Central;
  - Telegram sem poder de operar.
- **Ciência:**
  - Lab V2, V3 e V4 com pré-registro;
  - auditoria independente do motor (24-F);
  - estudo de condições de mercado (24-G);
  - custos (24-E);
  - auditoria econômica e camada de risco testada (V4);
  - sombra do V3 (04/01) e observação da B (11/01) com registros encadeados.
- **Infraestrutura:** VPS com contêineres saudáveis, backups, Central e domínio.

## 2. Indispensáveis ainda pendentes
1. **Avaliar o teste oficial depois de 15/01.** Com menos de 20 operações, o resultado é **inconclusivo**, e a proposta é uma extensão. Não há flexibilização.
2. **Decidir a correção das stablecoins no universo do V3, antes de 04/01** (AUDITORIA_24I §3.1).
3. **Corrigir o portão de oportunidade e o modo de regras** (AUDITORIA_24I §3.2 e §3.3). Isso só depois do teste, com autorização e em sombra lado a lado.
4. **Simplificar a arquitetura determinística** (AUDITORIA_24I §1): conselho fora do laço de decisão, ORACLE e PULSE numéricos. Depois do teste, com autorização.
5. **Alinhar as premissas de custo** entre a produção (0,10%) e a pesquisa (0,15%).
6. **Conferir a renovação da VPS** antes de 14/01, só pelo conector.
7. **Desligar a execução automática do Testnet ao fim da janela**, salvo confirmação do dono.

## 3. Desnecessárias (não fazer)
- Novos agentes, interfaces ou animações.
- Lab V5 agora.
- Mais estratégias sobre os mesmos dados históricos: já foram cerca de 130 tentativas, e cada nova só piora a correção estatística.
- Aumentar a frequência de reuniões, ativos ou limites para "gerar operações".
- Mais chamadas de IA no laço de decisão.

## 4. Riscos técnicos
- **Viés de universo** (stablecoins, sobrevivência) e premissas de custo diferentes.
- **Portão de oportunidade restritivo** e modo de regras travado (podem esconder ou impedir entradas legítimas).
- **Dependência de uma única VPS** (renovação, disco, cache de build de 10,7 GB) e de uma API pública de dados.
- **Atas com texto corrompido** e rótulos imprecisos (PULSE reaproveitado aparece como "ia").
- **Pendência de segurança:** a chave da Anthropic no histórico do shell da VPS ainda não teve rotação confirmada.

## 5. Riscos financeiros
- **Nenhuma estratégia aprovada:** V2 e V4 reprovados; V3 em confirmação.
- **O universo de altcoins perdeu 88%** entre 2019 e 2026. Exposição em regimes de baixa destrói capital.
- **Custos fixos de cerca de R$ 1,8 mil por ano** só empatam com capital ≥ R$ 18,6 mil, e isso no cenário otimista, que não está comprovado.
- **Risco de cauda:** quedas de 18% a 35% mesmo com a camada de risco, e de 77% a 99% sem ela.

## 6. Critérios para uma eventual autorização de operação real (todos obrigatórios)
1. **Estratégia aprovada por todos os critérios pré-registrados** em confirmação prospectiva independente: ≥ 180 dias, ≥ 30 operações fechadas, Sharpe líquido > 1, queda ≤ 25%, profit factor > 1,3, p < 0,05 depois de correção e superior ao BTC ajustado ao risco.
2. **Mais ≥ 90 dias na Arena** (simulação com a infraestrutura de produção), sem divergência entre a sombra e a produção.
3. **Teste oficial concluído** sem falhas técnicas abertas.
4. **Segurança:** a chave exposta rotacionada e a rotação confirmada; credenciais da corretora só com permissão de negociação, **sem saque**, e restritas por IP; MFA.
5. **Capital inicial pequeno e limitado**, definido pelo dono, com limite de perda que desliga a operação automaticamente, e nunca acima do que se pode perder.
6. **Autorização explícita e por escrito do dono**, depois de ler o relatório de riscos. Nada é promovido automaticamente.

**Situação em 17/12/2026: nenhum desses critérios está cumprido.** Operação real não é recomendada.
