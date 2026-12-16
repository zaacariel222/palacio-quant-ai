# Fase 24-E — Economia do sistema (antecipada para dezembro)

**Resumo:**
- Hoje o sistema custa cerca de **R$ 162 por mês**: R$ 137 de infraestrutura e até US$ 5 de IA, que é o próprio limite do sistema.
- Ainda não gerou nenhuma operação.
- Dos 24 agentes, **só o TREND emite sinal direcional**. Seis agentes de IA consomem 100% do custo de IA e nenhum deles muda decisões.
- Com R$ 10 mil de capital, o sistema precisaria render cerca de **1,9% ao mês bruto** só para empatar; a regra atual não chega perto disso (24-B).

> Módulo **isolado**: lê exportações somente-leitura do Postgres (SELECT) e não toca os agentes oficiais. Os agentes oficiais **não foram alterados** durante o teste prospectivo.

## 1. O que foi implementado
- `custos.py`: módulo isolado com custo por reunião, por agente, por decisão e por operação; custos fixos mensais (VPS e domínio); custo de IA por dia, com projeção limitada ao teto mensal; taxas de negociação; ponto de equilíbrio em cenários; contribuição mensurável de cada agente; e substitutos determinísticos propostos.
- `test_custos.py`: 5 testes com valores conhecidos, incluindo divisão por zero sem operações.
- `RESULTADO_24E.json`: saída agregada, sem identificadores de conta. As exportações brutas ficam fora do repositório.

## 2. Premissas e fontes
| Item | Valor | Fonte |
|---|---|---|
| VPS KVM 2 | R$ 108,99/mês | Conector Hostinger, leitura de 16/12/2026 (assinatura **sem renovação automática, expira 14/01/2027**; o dono informou que vai renovar) |
| Domínio .TECH | R$ 333,08/ano (R$ 27,76/mês) | Conector Hostinger, mesma leitura |
| Taxa de negociação | 0,10% por lado | Premissa do sistema (dossiê da reunião) |
| Derrapagem | 0,05% por lado | Premissa do sistema |
| IA | limite de US$ 0,50/dia e US$ 5/mês | Regra permanente do dono |
| Câmbio | R$ 5,00 e R$ 6,00 por US$ | **Cenários**, não cotação |
| Frequência de entradas | 8,4 por 30 dias | Medida em 8 anos de dados (24-B) |

## 3. Custos medidos (14/12 a 16/12/2026; 104 reuniões)
| Medida | Valor |
|---|---|
| IA total | US$ 0,505 |
| IA por reunião | US$ 0,0049 (só 58 das 104 reuniões chamaram IA) |
| IA por dia | 15/12: US$ 0,454 (dia completo); 16/12: US$ 0,051 (até 17 h UTC) |
| Projeção mensal de IA sem teto | US$ 7,58 (média dos dois dias; **acima do teto**) |
| IA mensal considerada | **US$ 5,00** (o sistema corta no teto; o orçamento do ORACLE já esgotou várias vezes) |
| Custo por decisão de compra ou venda | indefinido: nenhuma decisão diferente de WAIT |
| Custo por operação | indefinido: nenhuma operação |
| Custo fixo (VPS + domínio) | R$ 136,75/mês |
| Ida e volta por operação | 0,30% do valor negociado |

IA por agente:

| Agente | Modelo | Chamadas | US$ | US$ por chamada |
|---|---|---|---|---|
| CHALLENGER | Sonnet 5.5 | 14 | 0,182 | 0,0130 |
| MAGNUS | Sonnet 5.5 | 14 | 0,148 | 0,0106 |
| STRATEGIST | Sonnet 5.5 | 14 | 0,136 | 0,0097 |
| ORACLE | Haiku 5.5 | 51 | 0,026 | 0,0005 |
| SUPERVISOR | Haiku 5.5 | 14 | 0,008 | 0,0006 |
| PULSE | Haiku 5.5 | 18 | 0,005 | 0,0003 |

Os três agentes do conselho com Sonnet respondem por **92% do custo de IA**.

## 4. Ponto de equilíbrio (retorno bruto mensal necessário)
| Capital | 10% do capital por operação | 100% do capital por operação |
|---|---|---|
| R$ 5.000 | **3,5%/mês** (infra 3,2% + negociação 0,25%) | 5,8%/mês |
| R$ 10.000 | **1,9%/mês** (1,6% + 0,25%) | 4,1%/mês |
| R$ 50.000 | **0,6%/mês** (0,3% + 0,25%) | 2,8%/mês |

Câmbio de R$ 5,00/US$; com R$ 6,00, cada linha sobe 0,05–0,1 p.p. Para comparação, a regra oficial em 8 anos rendeu +3,8% (BTC) e +34% (ETH) **no total**, isto é, bem abaixo de 0,5% ao mês (24-B).

## 5. Contribuição mensurável dos agentes (80 reuniões com dossiê)
| Agente | Sinais diferentes de WAIT | Objeções | Custo de IA | Contribuição |
|---|---|---|---|---|
| TREND | 100% (15 BUY, 65 SELL) | 15 | 0 | Único avaliável. 32 sinais com 24 h à frente: 62,5% de acerto. **Não é significativo**: as janelas de 24 h se sobrepõem e a amostra efetiva é bem menor |
| VOLUME | 0% | 51 | 0 | Só objeções (retorno médio nas 24 h seguintes à objeção: −1,6%) |
| ORACLE, PULSE | 0% | 145 e 142 | US$ 0,031 | Só objeções, descritivas; não alteram a decisão |
| CHALLENGER, MAGNUS, STRATEGIST, SUPERVISOR | 0% | 35–36 | US$ 0,474 | Só objeções; **nenhuma decisão mudou** |
| Outros 15 agentes | 0% | 0 | 0 | **Nenhuma contribuição mensurável** |

Na 24-A, o motor de regras sozinho reproduziu 94 de 94 decisões. Portanto, **nenhum agente de IA alterou uma decisão** no período.

## 6. Substituição de IA por cálculo determinístico (proposta para DEPOIS do teste)
| Agente | Função atual | Substituto proposto |
|---|---|---|
| ORACLE | Resumo descritivo de mercado | Texto fixo preenchido por cálculo (o modo de cálculo já faz isso quando a IA pausa) |
| PULSE | Notícias e sentimento | Contagem determinística de títulos corroborados; IA no máximo 1 vez por dia |
| SUPERVISOR | Moderação | Regras de quórum e validação já existentes |
| STRATEGIST | Plano de ação | A regra do motor já decide 100% dos casos; IA só como explicação opcional |
| CHALLENGER | Contra-argumento | Lista determinística das objeções dos agentes de cálculo |
| MAGNUS | Síntese da decisão | A decisão já é do motor subordinado ao risco; IA só como narrativa |

Efeito estimado: o custo de IA cairia de até US$ 5/mês para próximo de zero (de R$ 25 a R$ 30 por mês), **sem mudar nenhuma decisão observada**. Isso reduz o ponto de equilíbrio com R$ 10 mil de 1,9% para cerca de 1,6% ao mês. **Não será feito durante o teste**: precisa de autorização e de implantação depois de 15/01.

## 7. Riscos e limitações
- Só 3 dias de dados de custo; a projeção de IA é instável e por isso foi limitada ao teto.
- Ainda não existe custo por operação real, porque não houve operação.
- O acerto do TREND tem amostra mínima e janelas sobrepostas: não é evidência.

## 8. Pendências
- Rodar o módulo novamente nos dias 7, 14 e 21 da janela, junto com os resumos descritivos.
- Avaliação final na Fase 25.
- **Renovação da VPS antes de 14/01/2027** (decisão e pagamento do dono).

## 9. Commits
Ver o histórico do branch `claude/fase-21-auditoria`.

## 10. Bloqueios
Nenhum. A operação oficial não foi tocada. Nada aqui é promessa de rentabilidade.
