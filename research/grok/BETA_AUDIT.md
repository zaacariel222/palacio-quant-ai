# Auditoria da Beta — Atualização

**Base:** commit `3e41bfb`  
**URL pública:** https://quantraderai.palaciododigital.com.br  
**Data:** 2026-12-14  
**Branch:** `grok/global-quant-research`  
**Main:** preservada  
**Cointegração:** laboratório (`bccd8bc`)

## Sessão sem login — Demonstração

Aberta em sessão anônima. Botão "Visitar a demonstração" leva ao ambiente 3D.

**Observado:**
- Banner: `DEMONSTRAÇÃO · SEM CONTA`
- Patrimônio virtual: 10.000,00 USDT
- Agentes ativos: 19 de 24
- Menu: EDIFÍCIO, DEPARTAMENTOS, FUNCIONÁRIOS, REUNIÕES, MERCADO, CARTEIRA, SIMULAÇÃO, CONFIGURAÇÕES
- Texto de entrada: "Sem conta: ambiente de demonstração com capital virtual, guardado só neste navegador enquanto a aba estiver aberta. Nenhum dinheiro real e nenhum dado privado."

Versão completa (não simplificada). Ambiente identificado como simulação.

**Rede:** sem acesso direto aos registros de rede nesta sessão. Não foi possível confirmar se a demo consulta API privada.

## Tabela de auditoria

| Item | Classificação | Evidência |
|------|---------------|-----------|
| Demo sem login carrega Agentes / Carteira / Simulador com ambiente de simulação | **PASSOU** | Sessão anônima em https://quantraderai.palaciododigital.com.br — banner `DEMONSTRAÇÃO · SEM CONTA`, menu com FUNCIONÁRIOS, CARTEIRA, SIMULAÇÃO, patrimônio virtual 10.000 USDT |
| Demo não consulta API privada | **BLOQUEADO** | Sem acesso aos registros de rede nesta sessão |
| Run 49193527494 — reinício e retomada no CI | **BLOQUEADO** | ID informado; não foi possível conferir o artefato do GitHub Actions nesta sessão |
| Worker na beta registrou ciclo com navegador fechado | **BLOQUEADO** | Exige logs do ambiente publicado; não disponíveis |
| Retomou após reinício sem duplicar tarefas | **BLOQUEADO** | Exige logs do ambiente publicado ou confirmação do run 49193527494 |
| Duas contas acessam apenas as próprias carteiras | **BLOQUEADO** | Exige teste com duas contas autorizadas; não realizado |

## Falhas que impedem uso

Nenhuma falha bloqueante identificada na demonstração pública sem login.  
Os itens **BLOQUEADO** impedem aprovação operacional do worker e do isolamento de carteiras, mas não impedem o uso da demo.

**Quem precisa corrigir / fornecer evidência:**
- Worker / logs de produção: equipe de deploy (Claude / infra).
- Isolamento de carteiras: teste com duas contas autorizadas (Lovable / auth).
- Run 49193527494: confirmar artefato no GitHub Actions.

## Status

- Main preservada.
- Cointegração permanece no laboratório.
- Demo pública acessível e identificada como simulação.
