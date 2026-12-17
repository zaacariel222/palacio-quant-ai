# Projeto S — Release Candidate 1.0 (Fase 24-K, 17/12/2026)

> Branch `claude/fase-24k-rc1` (criada da `claude/fase-24j-conclusao`). **Não publicada na produção.** A produção segue no commit 82f58e3 até o fim do teste oficial e a autorização do dono. Quant Lab V5 não iniciado. Somente simulação.

## 1. Conteúdo da RC 1.0
| Componente | Onde | Situação |
|---|---|---|
| Núcleo operacional (6 módulos) | `src/palacio/nucleo` | Pronto; em sombra por 30 dias desde 18/12 |
| Correções operacionais da 24-J | `src/palacio/orchestrator`, `custos.py`, `ai/gateway.py` | Prontas; não publicadas |
| Gestão de risco e de capital | `src/palacio/risk`, `nucleo/risco.py`, `nucleo/carteira.py` | Motor e limites sem alteração |
| Carteira simulada e reconciliação | `src/palacio/simulation/broker.py`, `nucleo/execucao.py` | Reconcilia a cada ciclo no núcleo |
| Histórico de operações | API `/ordens`, `/execucoes`, `/historico`, `/decisions/{id}/dossie` | Em produção |
| Monitoramento | `infra/supervisao` + `alertas.sh` | **Instalado em 17/12**; Telegram testado |
| Auditoria | trilha `audit` encadeada + `palacio-integridade` | Instalada (24-J) |
| Controle administrativo e botão de emergência | Central e linha de comando `halt`/`resume` | Em produção |
| Backup e restauração | contêiner de backup + `infra/rc1/testar_restauracao.sh` | Restauração **provada** em 17/12; prova semanal |
| Manual, atualização e rollback | `OPERATIONS_MANUAL.md`, `ROLLBACK_PLAN.md` | Escritos; imagens salvas |

Nenhuma funcionalidade estética nova. Nenhum agente novo. Nenhuma estratégia nova.

## 2. O que foi feito na 24-K
1. **Segurança (P0):** auditoria completa da VPS, do GitHub, do frontend, dos logs, das imagens e dos contêineres. A chave exposta **não é a da produção**. Instruções de revogação e o impacto sobre o teste estão em `SECURITY_AUDIT.md`. Achados novos: segredos compartilhados por todos os contêineres, e-mail pessoal como autor no repositório público, alertas antigos que nunca chegavam ao Telegram (corrigido) e imagem de reserva exposta ao `prune` (mitigado).
2. **Sombra do núcleo:** instalada e congelada antes da janela (18/12 a 17/01), usando as velas da produção, sem rede, sem credenciais e com classificação das divergências (IA, implementação, regras 24-J, carteira, falhas). Ver `SHADOW_CORE_COMPARISON.md`.
3. **Supervisão:** alertas de integridade, dados atrasados, serviços, ordens duplicadas, divergência contábil, exposição, falhas de execução, consumo (orçamento de IA e processador; disco e memória pelo `alertas.sh`) e vencimento da VPS. O envio usa o bot já vinculado, com o token dentro do contêiner do bot. Detecção validada com data simulada.
4. **Backup:** restauração do dump mais recente num Postgres descartável: 412 registros de auditoria, cadeia íntegra, cerca de 1 s.
5. **Rollback:** imagens da produção (82f58e3), da reserva e do frontend salvas com sha256.

## 3. Testes
- Suíte completa: **243 aprovados, 17 pulados** (os pulados exigem Postgres). São 230 da base mais a 24-J, 6 da sombra, 3 da supervisão e 4 da integridade.
- Validação operacional da 24-J (18 cenários) mantida.
- Na VPS: ciclo real da sombra, comparação, supervisão (execução real e com data simulada), envio de teste pelo Telegram e restauração.

## 4. Custos
- Infraestrutura: cerca de R$ 1.809 por ano (VPS e domínio, já contratados). **Nada contratado na 24-K.**
- Componentes novos: sem custo (rodam na VPS existente, sem rede ou só com leitura). A sombra não usa IA.
- Uso de recursos: a sombra leva cerca de 2 s por hora; a supervisão, menos de 1 s a cada 5 min; os arquivos de rollback ocupam 300 MB (há 71 GB livres).

## 5. Auditoria de eficiência financeira (só diagnóstico)
> Estes números **não** foram usados para ajustar parâmetros nem criar estratégias. Fonte: `research/fase24/auditoria_24k/OPERACOES_24K.json`, que bate exatamente com a comparação da 24-J (429 operações; −US$ 743,51; taxas de US$ 405,29). Período de 01/03/2025 a 15/12/2026, BTC e ETH, com o motor e as regras da produção sem IA.

### 5.1 Decomposição do resultado
| Componente | US$ |
|---|---|
| Resultado **antes** dos custos | **−135,58** |
| Taxas de entrada | −202,81 |
| Taxas de saída | −202,48 |
| Deslizamento (entrada e saída) | −202,64 |
| **Resultado líquido** | **−743,51** |

- **A estratégia não tem vantagem nem antes dos custos:** média de −US$ 0,32 por operação antes dos custos, contra um custo médio de US$ 1,42.
- Os custos representam **82%** da perda.
- Ganhadoras: 152 antes dos custos e 131 depois.
- Ganho médio de +12,44 contra perda média de −7,96, mas só 30,5% de acerto.
- Profit factor líquido: 0,69.

**Correção de um relatório anterior:** o `CONCLUSAO_24J.md` chamou US$ 405,29 de "taxas e deslizamento". Na verdade são só as taxas. O deslizamento soma mais US$ 202,64.

### 5.2 Por motivo de saída
| Saída | Operações | Antes dos custos | Custos | Líquido |
|---|---|---|---|---|
| TREND virou baixa (decisão) | 349 | −482,27 | 493,49 | **−975,76** |
| Stop (−3%) | 46 | −755,78 | 64,55 | −820,33 |
| Alvo (+6%) | 34 | +1.102,48 | 49,89 | +1.052,59 |

### 5.3 Por duração, motivo de entrada, condição de mercado e ativo
| Recorte | Operações | Líquido US$ | Observação |
|---|---|---|---|
| Duração < 3 h | 18 | −143,52 | 2 ganhadoras |
| 3–12 h | 83 | −542,87 | 7 ganhadoras |
| 12–48 h | 293 | −404,33 | quase zero antes dos custos (+10,42) |
| > 48 h | 35 | +347,22 | 32 ganhadoras |
| Entrada no início da alta | 149 | −405,16 | |
| Entrada quando as condições ficaram favoráveis (portão 24-J) | 280 | −338,35 | +57,90 antes dos custos |
| Mercado em alta nos 30 dias anteriores (> +5%) | 177 | −473,13 | |
| Mercado em baixa (< −5%) | 129 | −312,15 | |
| Mercado lateral | 123 | +41,76 | |
| Volatilidade (ATR) baixa / média / alta | 143 / 143 / 143 | −154,90 / −235,01 / −353,60 | cortes em 0,54% e 0,82% |
| BTC / ETH | 211 / 218 | −332,39 / −411,12 | |

### 5.4 Concentração das perdas
- Os 10% piores prejuízos somam 23,5% do total das perdas; os 20% piores, 41,9%; a metade pior, 76,9%. **As perdas são espalhadas, não concentradas.**
- Pior sequência: 18 perdas seguidas.
- Maior perda: −US$ 30,35 (stop no ETH).
- Ano: 2025, 208 operações e −413,97; 2026, 221 operações e −329,53. Pior mês: 12/2025 (−161,99).

### 5.5 Leitura (sem otimizar nada)
- A perda vem principalmente das saídas por virada do TREND: muitas operações curtas e pequenas, cada uma pagando cerca de 0,3% de custo completo.
- Os stops custam caro, e os alvos compensam só parcialmente.
- O pequeno saldo positivo das operações longas (> 48 h) e em mercado lateral foi **observado em dados já examinados**. Pela regra, isso não vira estratégia nem parâmetro.

## 6. Estados de conclusão
Ver `FINAL_CHECKLIST.md`.
- **A (produto):** perto de concluído; faltam a publicação autorizada após o teste e as pendências de segurança do dono.
- **B (estratégia validada):** não atingido.
- **C (operação real):** não autorizado.

## 7. Documentos
`RELEASE_CANDIDATE_1.md` · `SECURITY_AUDIT.md` · `SHADOW_CORE_COMPARISON.md` · `OPERATIONS_MANUAL.md` · `ROLLBACK_PLAN.md` · `FINAL_CHECKLIST.md` (todos em `docs/rc1/`).
