# Engenheiro autônomo: revisão contra o fluxo de 9 passos

Revisados: `autonomo/{engenheiro,sandbox,revisor,niveis}.py`, `tests/test_fase24o_autonomo.py`, `tests/test_fase24p_sandbox.py`. Novo (aditivo): `src/palacio/autonomo/candidata.py` e `tests/test_hml_engenheiro_candidata.py`. Sem IA: o gerador de patches é injetado e determinístico.

| Passo | Antes | Situação |
|---|---|---|
| 1 Detectar falha | `autorrecuperacao.Sintoma`, `operacional.Recuperador` | Existe; ligação ao engenheiro só por escalonamento |
| 2 Causa provável | `autorrecuperacao.diagnosticar`, `engenheiro.componentes` | Existe (por regras e traceback) |
| 3 Reproduzir isolado | teste de reprodução deve falhar no original, no sandbox | Existe |
| 4 Propor correção | `Gerador.patch` | Existe (gerador injetado) |
| 5 Teste de regressão | o teste de reprodução entra na proposta | Existe |
| 6 Executar suíte | `Sandbox.testes` | Existe, **só nos arquivos entregues ao sandbox, não a suíte completa do repositório** |
| 7 Revisão independente | `revisor.revisar` (reexecuta tudo) | Existe |
| 8 Registrar candidata | `Proposta` só em memória | **Faltava.** `RegistroCandidatas` (SQLite só de acréscimo; rejeitadas também ficam, com motivo) |
| 9 Preparar rollback | `Proposta.reversao` em memória | **Faltava persistência verificável.** `Rollback` com hashes antes/depois, recusa reverter se o arquivo mudou depois, diff inverso, função pura (não escreve) |

## Garantias testadas
- Nenhuma função do módulo novo escreve fora do sandbox, faz deploy ou chama rede (teste por AST).
- 23 caminhos protegidos recusados sem registrar candidata: risco, config, corretora, exchange, service, contas, auth, pipeline, estratégias (nucleo, quant), infra, CI, pyproject, credenciais, o próprio registro, absolutos e `../`.
- Liberação exige assinatura humana (HMAC) **vinculada à candidata e ao hash do diff**; assinatura de outra candidata ou a genérica não vale; candidata rejeitada nunca é liberada; parada de emergência bloqueia.
- Ciclo completo com bug sintético (`media([])` divide por zero): reprodução falha, patch, 100% dos testes do sandbox passam, revisor aprova para revisão humana, candidata e rollback registrados, estado `aplicada=False`.

## Defeitos encontrados
- **B-1** `niveis.PROTEGIDOS` não cobre exchange, service, contas, auth, infra, CI, pipeline nem estratégias. O engenheiro oficial aceitaria esses alvos (o patch seria só uma proposta, mas sem recusa). Mitigado em `candidata.PROTEGIDOS_ADICIONAIS`; correção definitiva em `niveis.py` (protegido) fica para o dono.
- **B-2** teste de reprodução em caminho protegido faz `Engenheiro.investigar` lançar `CaminhoProibido` sem tratar (falha fechada, mas como exceção). Documentado em teste; não alterei `engenheiro.py`.
- **B-3** `revisor.liberar_para_producao` assina o alvo fixo `"proposta"`: uma assinatura serve para qualquer proposta. Corrigido só no caminho novo (`RegistroCandidatas.autorizar`).
- **B-4** "Independência" do revisor é nominal: basta `revisor_id != autor`; é o mesmo código, não outro agente. Mitigação existente: reexecuta tudo em sandboxes novos.

## O que NÃO consegue corrigir sozinho
Qualquer coisa em caminho protegido; credenciais, permissões, limites de risco, orçamento (VERMELHO); aplicar em produção (exige o fundador); bugs que não reproduz em teste (devolve NAO_REPRODUZIDO); falhas que dependem de dados, rede ou VPS fora do sandbox; problemas que só aparecem na suíte completa; qualquer correção real, já que o gerador com IA não foi usado (exigiria chamada paga). O sandbox isola processo e ambiente, não é contêiner.
