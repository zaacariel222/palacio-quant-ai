# Prontidão para produção — Fase 24-P

**Veredito: NÃO PRONTO para substituir a produção. Nada foi implantado.** A produção (commit 82f58e3) segue intacta e o teste oficial de 30 dias (início 16/12/2026 00:00 UTC; avaliação ≥ 15/01/2027) não foi tocado. Esta fase prova **comportamento sob simulação**, não resultado financeiro.

## O que está comprovado (reproduzível: `pytest tests/test_fase24p_*.py`)
- As funções reais dos 24 agentes foram exercitadas, inclusive os 7 que antes não tinham teste da função real (FLOW, EXECUTOR, AUDITOR, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS).
- O ciclo integrado bloqueia dado ruim, não duplica, se recupera de queda real de processo e respeita orçamento.
- Defeitos encontrados e corrigidos **no código experimental** (lista em `RELATORIO_24P.md`).

## O que NÃO está comprovado
| Item | Situação |
|---|---|
| Rentabilidade de qualquer estratégia | **Nenhuma evidência**; todas reprovadas na 24-M |
| Valor da IA nas decisões | **NÃO VERIFICADO** (3 chamadas reais; IA não mudou nenhuma de 14 decisões) |
| 99,9 % de disponibilidade | **Não provado**; só 500 ciclos simulados |
| Suporte a PostgreSQL / servidor / Redis | 17 testes **ignorados** aqui; dependem de instalações não autorizadas (`TESTES_IGNORADOS.md`) |
| Contêiner descartável | Código pronto, **nunca executado** (sem Docker) |
| Limites de processo no Linux | Código pronto, **não executado** (só Windows testado) |
| Queda de energia, disco cheio, rede real, dois processos no mesmo banco | **Não testados** |
| Telegram real, corretora testnet real | **Não testados** (simulados) |

## Defeitos de produção ainda abertos (não corrigidos: produção não foi alterada)
1. SENTINEL de produção declara "dados íntegros" com dado ruim (7/17 cenários) e a produção compra em 2/13 cenários de dado ruim.
2. Sete exceções nuas em agentes de função isolada (FLOW, GUARDIAN, CAPITAL, ORACLE, PULSE) — contidas pelo pipeline, mas viram "erro" e não cautela.
3. `Pipeline.execute` chama `ctx.refresh()` sem proteção: falha derruba o ciclo (fail-closed; sem execução).
4. ORACLE com cota esgotada: 32 de 92 execuções falharam.

## Limites de autonomia (mantidos)
IA subordinada ao motor de risco independente; sem dinheiro real; Telegram sem comandos de compra/venda/risco/gasto; engenheiro autônomo só propõe, em sandbox, sem credenciais, sem publicar; gerador ≠ aprovador; revisão independente; sem deploy automático; sem merge na principal; sem aumento de orçamento.

## Plano de implantação futura (somente depois de 15/01/2027, com autorização do fundador)
1. Fim do teste oficial e avaliação; decisão do fundador sobre renovar a VPS (**expira 14/01/2027 13:24 UTC, sem renovação automática**).
2. Executar os 17 testes ignorados num ambiente de CI/descartável (autorizar downloads antes).
3. Revisão independente (Grok) do diff 24-M/N/O/P; prova de regressão: v3 = produção com dado limpo.
4. **Sombra em produção**: pacote experimental só lê e registra, sem decidir, por ≥ 14 dias; comparar com a produção.
5. Troca por etapas e por *feature flag*: primeiro a validação de dados (SENTINEL blindado), depois ORACLE otimizado, depois o resto. Um passo por vez, com critérios de saída.
6. Monitor externo à VPS (batimento) e rotina de backup/arquivamento antes de ligar a autorrecuperação.

## Plano de reversão
- Cada etapa atrás de *feature flag* desligada por padrão; reverter = desligar a flag (sem deploy).
- Código anterior preservado por tag/commit (82f58e3 é a produção atual). Reversão de código: `git revert` do merge (nunca force-push).
- Banco: backup antes de cada etapa; as tabelas novas são aditivas (não alteram as existentes).
- Gatilhos de reversão: qualquer ordem inesperada, divergência de decisão sem explicação, erro sustentado, custo acima do orçamento.

## Decisões que são do fundador
Renovar (ou não) a VPS antes de 14/01/2027; integrar só depois de 15/01/2027; autorizar downloads (pacotes, PostgreSQL, Docker) para os testes ignorados e para o contêiner; autorizar monitor externo.
