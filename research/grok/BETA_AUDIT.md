# Auditoria da Beta — Relatório inicial

**Data:** 2026-12-14  
**Branch de pesquisa:** `grok/global-quant-research`  
**Main:** preservada  
**Escopo:** simulação / laboratório apenas

## Cointegração (fechada)

- Hash de fechamento: `bccd8bc`
- Handoff: `research/grok/HANDOFF_COINTEGRATION.md`
- Quebra de hedge ratio demonstrada em exemplo sintético; teste automatizado verifica apenas formato do resultado.

## Itens da auditoria da beta

### 1. Worker registrou ciclo com navegador fechado
**Classificação: BLOQUEADO**

Evidência disponível:
- Commit `46a889fb` (Claude): "infra: PostgreSQL, Redis, trabalhador separado, HTTPS/WSS pelo Caddy..."
- Commit `791f788` (Muse/zaacariel): "Fase 02 (2/2): serviço contínuo orientado a eventos..."

Não há log ou relatório explícito de ciclo executado com navegador fechado. Depende de URL de teste ou artefato de execução.

### 2. Retomou após reinício sem duplicar tarefas
**Classificação: BLOQUEADO**

Evidência disponível:
- Commit `d6d31e4` (Claude): "integração: ... recuperação de falhas"
- Commit `172d82a` (Claude): "risco: ... chave de duplicidade e carteira transacional"

Mecanismos de recuperação e chave de duplicidade existem no código. Não há evidência de teste de reinício real sem duplicação. Depende de URL de teste ou log de execução.

### 3. Duas contas acessam apenas as próprias carteiras
**Classificação: BLOQUEADO**

Evidência disponível:
- Commit `f0d3f34` (Claude): "api: login Supabase com papéis e 2FA..."
- Commit `7d45534` (Claude): "feat(auth): aceita emissores extras do Lovable Cloud..."
- Commit `172d82a` (Claude): carteira transacional com isolamento.

Isolamento de carteira está no desenho. Não há teste de duas contas reais documentado. Depende de URL de teste ou evidência de sessão multi-usuário.

## O que já foi entregue (revisão)

| Fonte | Entrega | Commit / evidência |
|-------|---------|----------------------|
| Claude | Infra, auth, risco, recuperação | `46a889fb`, `f0d3f34`, `172d82a`, `d6d31e4` |
| Muse | Fases 02/03 operacionais | `c692b14`, `791f788`, `e882f40` |
| Lovable | Integração frontend | `b1ca974` (merge), `ae1d020` |

## Verificações que dependem de URL de teste

1. Ciclo do worker com navegador fechado.
2. Retomada após reinício sem duplicação de tarefas.
3. Isolamento de carteiras entre duas contas.

Enquanto a URL de teste não estiver disponível, esses itens permanecem **BLOQUEADO**.

## Status

- Main preservada.
- Tudo em simulação / laboratório.
- Cointegração fechada em `bccd8bc`.
