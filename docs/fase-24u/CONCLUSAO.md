# Conclusão do produto — checklist e plano (19/12/2026)

## A. Aceleração da 24-T (cálculo; NADA alterado)
966 chamadas restantes. Custo esperado **US$ 0,13** (pior caso 0,40). Gasto até agora 0,0595 => total esperado ~0,19 (pior 0,46 < 0,84). Tempo ~45 min (2,6 s por chamada).

| Limite (dia UTC 19/12) | Com parcela 0,30 | Situação |
|---|---|---|
| Avaliação hoje | 0,0296 já gasto; restam 0,27 | cobre o esperado 2x; no pior caso para sozinho e termina após 00:00 UTC |
| Global diário 0,50 | produção 0,0025 + 0,30 + margem 0,10 = 0,40 | ok |
| Mensal 5,00 | 0,69 (produção) + até 0,46 | ok |
| Total avaliação 0,84 | máximo 0,46 | ok |

**Risco:** a chave da avaliação é separada, então o limite da produção não enxerga esse gasto. Em 15/12 a produção gastou US$ 0,454 num dia (causa não investigada); repetido hoje, o total passaria de 0,50. Nos dias 16–18 foi 0,05–0,09.
**AUTORIZADO pelo fundador em 18/12, 21h25 BRT; aplicado só para o dia 19/12 UTC (branch 24-T, 28cb49f, CI 855 ok).** Plano original: mudar uma constante (`TETO_DIA`) e testes (~20 min com CI); o mesmo comando. Pode ser hoje, até 00:00 UTC (21:00 de Brasília). A 1 repetição continua sendo 1 repetição.

## B. Impedimentos reais
### Para concluir o produto (A)
1. **VPS vence 14/01/2027 sem renovação**, antes do fim do teste (>= 15/01). Ação do fundador. **O mais grave.**
2. Publicar as correções já prontas (24-J e seguintes) e unir branches à main: só depois do teste, com autorização. Hoje a produção roda código anterior.
3. Segurança pendente do dono: revogar a chave Anthropic completa que está em `/root/.bash_history` (difere da de produção) e autorizar a limpeza.
4. Integração frontend/backend: contêineres saudáveis, mas a conferência tela x API **NÃO VERIFICADA** nesta sessão. Último registro (fase 10): telas de histórico, reuniões, memórias, curva, relatórios e auditoria ainda locais.
5. PRs: criados pelo dono.

### Para colocar os módulos experimentais em produção
24-U (hierarquia, memórias, conselho, verificadores) não está ligada ao worker; falta integração, medição na VPS, revisor autenticado e autorização. **Não é necessária para entregar o produto atual** e não deve entrar antes do fim do teste.

### Para comprovar rentabilidade (B e C)
1. Não há estratégia aprovada: V2, V4 e a academia reprovaram; a oficial perde antes dos custos (24-K).
2. Não há mais histórico inédito: só dado futuro. Teste oficial até >= 15/01; sombra V3 a partir de 04/01 (hipótese congelada); confirmação exige >= 180 dias e >= 30 operações => **não antes de ~julho/2027**.
3. Custo fixo de R$ 109/mês sobre R$ 500 exige >= 22% ao mês bruto (24-S M7): inviável com esse capital.

## C. Desenvolvimento / validação / dependências
| Item | Desenvolvimento | Validação pendente | Depende de |
|---|---|---|---|
| 24 agentes, risco, simulação, Testnet | concluído | teste de 30 dias | VPS viva |
| Monitoramento, integridade, supervisão, backup | instalado | restauração semanal (acompanhar) | - |
| Autorrecuperação (24-N/24-J) | concluída em código | em produção: parcial, NÃO VERIFICADA | publicação |
| Mega Brain, hierarquia, memória, aprendizado, academia (24-M/U) | experimental concluído | efeito em agentes reais: não comprovado | orçamento + autorização |
| Avaliação da inteligência (24-T) | concluída | 966 respostas | chave do dono, autorização |
| Integração frontend/backend | parcial | conferência tela x API | - |
| V3 sombra | instalada | começa 04/01 | tempo |

Validação financeira independente: **nada a antecipar no código**; V3 e B estão congeladas e instaladas. O que falta é tempo e VPS. Tarefa antecipável sem interferir: corrigir os 3 defeitos de relatório do lab_v2 (não muda decisão).

## D. Plano
* **24 h:** autorizar e terminar a 24-T; relatório final dos 6 agentes; decidir a renovação da VPS; revogar a chave antiga.
* **48 h:** conferência tela x API (só leitura) e lista de diferenças; PRs abertos para revisão; checklist de publicação pós-teste com rollback.
* **72 h:** fechar pendências da conferência em branch (sem deploy); manual de operação atualizado; pacote de preservação com cópia externa.
* **Não cabe em 72 h:** fim do teste (15/01), confirmação prospectiva (meses), qualquer prova de rentabilidade.
