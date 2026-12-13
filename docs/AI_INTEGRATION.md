# Integração com Modelos de IA — Fase 03

## Adaptadores (`src/core/llm_providers.py`)

| Provedor | Endpoint | Credencial (ambiente) |
|---|---|---|
| Anthropic Claude | `api.anthropic.com/v1/messages` | `ANTHROPIC_API_KEY` |
| xAI Grok | `api.x.ai/v1/chat/completions` | `XAI_API_KEY` |
| OpenAI | `api.openai.com/v1/chat/completions` | `OPENAI_API_KEY` |
| Google Gemini | `generativelanguage.googleapis.com/v1beta` | `GEMINI_API_KEY` |
| Local (Ollama) | `localhost:11434/api/chat` | nenhuma |

Configuração por agente em `config/models.yaml`, formato `provedor:modelo`. Estado atual: todos em `simulated` (determinístico, custo zero). Os agentes de interpretação (ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS, AUDITOR) estão prontos para `claude:claude-sonnet-4-5` ou equivalente; os demais permanecem matemáticos/estatísticos.

## Controles implementados

- **Sem chamada paga sem credencial e orçamento**: `LLM_DAILY_BUDGET_USD` precisa ser > 0; orçamento esgotado bloqueia e registra.
- **Chamadas estruturadas**: resposta obrigatoriamente em JSON validado por schema Pydantic (`Interpretation`).
- **Bloqueio de inconsistência**: números citados na resposta precisam existir no contexto fornecido (fundamentação numérica); resposta fora do schema é descartada com registro.
- **Tokens e custos**: uso retornado pelo provedor, custo por tabela de preços configurável, acumulado na carteira (`ai_cost_usd`) e no histórico do agente.
- **Cache**: por hash de (provedor, modelo, prompt), TTL de 1h.
- **Timeout**: 30 s por chamada; falha do provedor vira fallback determinístico registrado.
- **Registro do modelo**: cada interpretação guarda provedor, modelo, tokens, custo e latência em `llm_record`.

## Papel da IA generativa

A camada de IA **interpreta** relatórios determinísticos (refina resumo, destaca pontos e incertezas). Ela nunca calcula indicadores, nunca altera limites de risco e nunca decide sozinha: a proposta do MAGNUS continua determinística e o motor de risco mantém o veto. Sem IA real configurada, os agentes operam com o fallback determinístico e declaram isso em `llm_status`.

## Para ativar

```bash
export ANTHROPIC_API_KEY=...        # via cofre seguro, nunca no código
export LLM_DAILY_BUDGET_USD=5
# em config/models.yaml: 22_magnus: claude:claude-sonnet-4-5
```
