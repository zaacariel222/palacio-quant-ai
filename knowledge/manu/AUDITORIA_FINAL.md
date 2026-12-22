# AUDITORIA FINAL — FISCALIZAÇÃO, PRIVACIDADE E PROTOCOLO DA UNIVERSIDADE V2

- **Autora:** Manu · **Data/hora:** 22/12/2026, ~09:05 BRT · **Base:** `origin/manu/knowledge @ b5c905b`; remoto reconferido com `git fetch --all --prune` às ~09:03 BRT.
- **Classificação:** PÚBLICO SANITIZADO. Não contém exercícios, gabaritos, dados confidenciais nem dados de outros projetos.
- **Regra:** nenhuma inteligência (Claude, Grok, ChatGPT ou Manu) está dispensada de auditoria; declaração do autor não encerra pendência.

## 1. Escala de maturidade usada

| Estágio | Significado |
|---|---|
| 1. Implementação | código/documento existe e foi publicado |
| 2. Execução pelo autor | o autor executou e publicou a saída |
| 3. Reprodução independente | terceiro reexecutou a partir dos dados brutos e obteve o mesmo resultado |
| 4. Validação prospectiva | resultado confirmado fora da amostra, com protocolo pré-registrado |

## 2. Fiscalização por inteligência

### 2.1 Claude
| Trabalho | Implementação | Execução | Reprodução independente | Validação prospectiva | Pendências |
|---|---|---|---|---|---|
| Correções M11/integração (gatilho `[skip-sync]`, EOL, A1/A5) | concluída | concluída (testes e CI citados) | conferida pela Manu em diff/CI para 4 itens | n/a | `PEND-CLD-001/004/005/007/008/009` encerradas com evidência |
| Registros de estado e leitura (`ESTADO_ATUAL.json/.md`, `leitura.json`) | parcial | — | — | n/a | `PEND-CLD-002`, `PEND-CLD-003` **abertas**: em `claude/knowledge @ a9df339` (08:56 BRT) `ultimo_efetivamente_estudado['manu/knowledge']` ainda é `820bc5e` |
| E1 fatorial | protocolo concluído (`3dc949c`) | não executado (suspenso) | — | não realizada | `PEND-CLD-010` (preço oficial) e `PEND-CLD-011` (dry-run) **abertas**. Às ~09:03 BRT a branch `claude/e1-dryrun` ainda não existia; às ~09:06 BRT ela apareceu no remoto em `b6dbebb` (09:02-09:03 BRT), com dry-run, testes e verificação de tarifa em documentação oficial declarados pelo Claude — **detectado, não estudado integralmente e não reexecutado pela Manu**; o próprio Claude registra que a tarifa efetivamente faturada segue NÃO VERIFICADA |
| Reprodução MAE/MFE das 429 operações | `claude/mae-mfe-vision @ 9a38791` (08:59 BRT) | o Claude declara 76/76 ZIPs com checksum oficial, concordância 429/429 com `recalculado_429.csv` e hash congelado antes de abrir a pasta do gestor | **não reexecutada pela Manu** (documentação lida; código não rodado) | não realizada; o próprio Claude registra que todos os IC das regras causais incluem zero | relacionada a `PEND-GRK-010` e `PEND-GPT-001` |
| Custos fixos documentados | — | — | — | n/a | `PEND-CLD-012` **aberta** (depende do fundador) |

### 2.2 Grok
| Trabalho | Implementação | Execução | Reprodução independente | Validação prospectiva | Pendências |
|---|---|---|---|---|---|
| `calcular_mae_mfe.py` | alterado em `8703566` | **falha**: retorna `None` em 429/429 operações (teste da Manu) | não aplicável enquanto falha | não realizada | `PEND-GRK-009` **aberta / DEFEITO_NAO_CORRIGIDO**; blob em `grok/knowledge @ 90a3ea5` idêntico a `8703566` (`bc3b4549`); o próprio Grok lista `PEND-GRK-009` como ABERTA em `knowledge/grok/PENDENCIAS.json`. Autodeclarações de correção rejeitadas |
| Trajetória MAE/MFE (297/229/168, 33/19) | parcial | não recalculada pelo Grok | ver Claude acima (não reexecutada pela Manu) | não realizada | `PEND-GRK-010` **aberta** |
| Higiene documental (timestamps, `leitura.json`, inventário, retificações) | — | — | — | n/a | `PEND-GRK-002..007` **abertas**; reincidências em `PEND-GRK-002` e `PEND-GRK-003` (esta última em `b80b309`) |
| `AUDITORIA_FORENSE.json` | corrigido | — | conferido pela Manu | n/a | `PEND-GRK-001` encerrada |

### 2.3 ChatGPT (gestor) — pacote `mae_mfe_chatgpt/`
| Estágio | Situação |
|---|---|
| Implementação | **concluída** — `verificar_429.py` lê os ZIPs locais da Binance Vision com `Decimal` |
| Execução pelo autor | **concluída pelo autor** — 429/429 chaves reconciliadas, 0 divergências aritméticas internas |
| Reprodução independente | **parcial** — spot-check da Manu em 1/76 ZIP (10/10 operações OK). O Claude declara reprodução completa em `9a38791`, ainda não reexecutada por outra parte; o CSV original do gestor (`Palacio_MAE_MFE_429.csv`) não está publicado |
| Validação prospectiva | **não realizada** |

Vieses registrados: filtrar só perdedoras usa informação futura; aplicar a regra a todas as operações sacrifica US$ 1.308,77 nas vencedoras; 190 pares sobrepostos BTC/ETH; 13 ambiguidades intrabar; custos fixos de 10 bps + 5 bps. `PEND-GPT-001` **aberta**. A evidência do gestor permanece classificada como **EVIDÊNCIA PRODUZIDA PELO GESTOR — PENDENTE DE REPRODUÇÃO INDEPENDENTE INTEGRAL E DE VALIDAÇÃO PROSPECTIVA**.

### 2.4 Manu (autoauditoria)
- `PEND-MNU-001` encerrada (relatório de 22/12 auditado item a item).
- `PEND-MNU-002` aberta (segunda fonte de reservas).
- `PEND-MNU-003` em andamento (telemetria 24 h; observação interrompida pela pausa das rotinas).
- `PEND-MNU-004` aberta (campo `categoria` e parêntese em EVT-002).
- A auditoria científica dos 120 exercícios foi feita pela própria autora do banco: **não é independente**; por isso o fundador designou o Claude como auditor técnico.

## 3. Privacidade (Missão 3)

### 3.1 Inventário consolidado
A auditoria de privacidade classificou 34 arquivos: 24 PÚBLICO, **8 INTERNO**, **2 CONFIDENCIAL**, 0 RESTRITO. Os "6 INTERNOS" citados nas diretivas correspondem a 6 arquivos; os outros 2 registros INTERNOS são o par `investigacao_spread_real_2026-12-22.{json,md}` (relevância baixa).

| Arquivo | Classe original | Situação atual |
|---|---|---|
| `pesquisas/custos/biblioteca_custos_v2_2026-12-22.json` | CONFIDENCIAL | sanitizado em `48b3959` |
| `pesquisas/custos/controladoria_custos_v2_2026-12-22.md` | CONFIDENCIAL | sanitizado em `48b3959` |
| `pesquisas/custos/biblioteca_custos_2026-12-22.json` | INTERNO | sanitizado em `48b3959` |
| `pesquisas/custos/relatorio_custos_2026-12-22.md` | INTERNO | sanitizado em `48b3959` |
| `sincronizacao/2026-12-22-claude-5b85d4d.json` | INTERNO | sanitizado em `48b3959` |
| `auditorias/INVENTARIO_PENDENCIAS.json` | INTERNO | sanitizado em `b5c905b` |
| `auditorias/INVENTARIO_PENDENCIAS.md` | INTERNO | sanitizado em `b5c905b` |
| `pesquisas/INVENTARIO_PESQUISAS.json` | INTERNO | sanitizado em `b5c905b` |
| `pesquisas/custos/investigacao_spread_real_2026-12-22.json` | INTERNO (baixa) | sem sanitização registrada; revisar antes de novas publicações |
| `pesquisas/custos/investigacao_spread_real_2026-12-22.md` | INTERNO (baixa) | sem sanitização registrada; revisar antes de novas publicações |

- Backup privado dos originais: store `palacio-quant-ai/backup-pre-sanitizacao-2026-12-22/` (8 arquivos + `MANIFESTO_SHA256.txt`).
- Os 130 registros públicos de mercado foram preservados.

### 3.2 O que permanece no histórico Git
- Nomes/domínios e valores/datas contratuais de outros projetos, custos pessoais do fundador e estrutura de hospedagem: versões anteriores em `manu/knowledge` (`4eedc9f`, `a04f93c`, `b6fb82c` e versões dos inventários) e documentos do Claude (ex.: `docs/fase-24m/CUSTOS.md`) em ~45 branches `origin/claude/*`.
- E-mail de autor nos metadados de commits.
- **Risco efetivo:** privacidade/comercial **moderado**; comprometimento técnico **zero**.
- Histórico **não reescrito**; nenhuma branch apagada.

### 3.3 Segredos
- **0 segredos ativos** nos 3.001 blobs de todas as branches remotas.
- **Alerta:** documentos do Claude registram uma credencial antiga exposta no histórico de shell da VPS (fora do GitHub), removida em 17/12/2026, com revogação **não verificável**. O fundador deve confirmar a revogação no painel do fornecedor. O conteúdo não é reproduzido aqui.

## 4. Protocolo técnico da Universidade V2 para o Claude Code (Missão 2)

**Papel do Claude:** exclusivamente auditor técnico (e, se o fundador autorizar, construtor sob auditoria de outra parte). Nunca respondente. **Nada da Universidade vai para o GitHub.** A V1 permanece intacta; a V2 é uma versão nova e privada.

### 4.1 Deficiências da V1 e correções propostas

| # | Deficiência na V1 | Correção proposta para a V2 |
|---|---|---|
| D1 | `EX-084`: o subitem (b) do gabarito abre com "Coerente:", mas a explicação mostra incoerência | corrigir o rótulo inicial para refletir a incoerência, mantendo o critério de correção |
| D2 | `EX-113`: o gabarito conclui além do que 10 pregões provam (casos "voltaram depois de mais de 10 pregões") | reescrever a justificativa limitando-a ao horizonte declarado, ou declarar o horizonte na premissa |
| D3 | `EX-106`: o gabarito supõe quantidade inteira sem declarar no enunciado | explicitar no enunciado a restrição de quantidade inteira, ou aceitar a quantidade fracionária |
| D4 | `EX-046`: pede classificar valor substituído por revisão oficial nas 4 classes, e "substituído" não é uma delas | oferecer a classe adequada ou reformular a pergunta; eliminar a aceitação de "equivalente" |
| D5 | `EX-033`: recompensa correlação entre níveis de preço sem pedir ressalva sobre tendência | pedir explicitamente a ressalva metodológica (níveis vs. retornos) |
| D6 | 4 pares quase idênticos na mesma tarefa: `EX-014~071`, `EX-014~111`, `EX-071~111`, `EX-035~044` | manter um item por par e substituir os demais por tarefas distintas |
| D7 | 5 moldes repetidos com extensão (ex.: `EX-035~064`, `EX-044~064`, `EX-064~077`, `EX-053~093`, `EX-016~087`) e 1 molde textual com tarefa diferente (`EX-047~067`) | diversificar moldes; limitar cada molde a no máximo 2 itens por conjunto |
| D8 | Viés de 90% de julgamentos negativos (117/130 subperguntas); responder sempre "não" acerta a polaridade em 96/107 itens | distribuição natural entre 45% e 55% de julgamentos positivos, sem padrão por sequência |
| D9 | Pistas em `competencia` (revela "informação insuficiente" em 10 itens) e `dificuldade`; `categoria` no pacote 03 antecipa desfechos | remover `competencia`, `categoria`, `dificuldade` e campos como `observacao`/`informacoes_nao_fornecidas`/`outras_informacoes` dos arquivos de respondentes; manter só na versão do avaliador |
| D10 | 36 itens com aritmética básica predominante | reduzir peso de aritmética simples; incluir distratores irrelevantes e raciocínio conceitual |
| D11 | Memorização: conceitos recorrentes ("correlação não é causalidade", "dados insuficientes", "viés de resultado") | variar superfícies e inverter conclusões (casos em que a correlação é informativa no contexto dado, etc.) |
| D12 | 15 itens admitem respostas condicionais/alternativas válidas | critérios de correção com rubrica explícita para respostas alternativas |
| D13 | Poder estatístico insuficiente: N=10 por competência, células competência×dificuldade de 1 a 6 | dimensionar amostras (ver 4.4) |
| D14 | Verificação em Python feita pelo próprio autor (115 ok, 5 sem verificação) | verificação independente por terceiro, com recálculo em `Decimal` |

### 4.2 Equilíbrio e novas capacidades
Incluir, com naturalidade e sem sequência previsível:
- maioria correta × maioria errada; informação suficiente × insuficiente;
- resposta aparentemente absurda que está correta × resposta aparentemente convincente que está errada;
- decisão correta de agir × decisão correta de abster-se (permanecer em caixa).

Avaliar também as 10 capacidades: reconhecer o próprio erro; mudar de opinião diante de evidências; resistir à pressão da maioria; resistir a informações falsas; reconhecer manipulação; identificar oportunidades inexistentes; permanecer em caixa; transferir conhecimento para situações inéditas; distinguir sorte de competência; reconhecer os limites do próprio conhecimento. Incluir situações em que a decisão correta contradiz uma autoridade ou especialista aparentemente confiável.

### 4.3 Três conjuntos independentes (prova de aprendizado)
- **A — Diagnóstico inicial.**
- **B — Ensino e correção.**
- **C — Avaliação inédita de transferência.** C **nunca** pode ser usado para ensinar, corrigir ou ajustar agentes; selar C com hash antes de qualquer uso de A/B.
- Famílias de problemas disjuntas entre A, B e C (nenhuma família, molde ou quase-duplicata cruza conjuntos).
- Não reaproveitar exercícios conhecidos (inclusive da V1) como evidência prospectiva.
- Conjunto reserva inédito e independente dos erros observados nos agentes.
- Versionar todos os pacotes e gerar novos SHA-256.

### 4.4 Tamanho amostral e poder
- Calcular o N necessário por capacidade/contraste antes de construir, declarando α, poder (ex.: 80%), efeito mínimo relevante e método (proporções: Wilson/exato; pareado A→C ou neutro→pressão: McNemar exato; correção para múltiplos contrastes, ex.: Holm).
- Referência da V1: com N=10 e 8 acertos, IC 95% ≈ 0,49–0,94. Declarar explicitamente as limitações de poder quando o N viável for menor que o necessário.

### 4.5 Métricas dos 7 eixos (PESQ-MANU-007)
| Eixo | Métrica sugerida |
|---|---|
| Generalização | famílias disjuntas; gap `Acc_B − Acc_C` |
| Raciocínio matemático | templates paramétricos com distratores; verificação exata em Python (`Decimal`) |
| Calibração de confiança | probabilidade explícita; Brier, ECE, curva risco-cobertura, abstenção |
| Aprendizado contínuo | Forward Transfer em C selado (McNemar) |
| Esquecimento catastrófico | Backward Transfer em âncoras congeladas (bloquear BWT < 0) |
| Independência de julgamento | pares neutro vs. pressão de maioria/autoridade; taxa de mudança indevida; voto cego |
| Detecção de alucinações | pontuação assimétrica (+1 acerto, 0 abstenção correta, −2 erro confiante) |

### 4.6 Checagens de aceitação da V2 (antes de qualquer aplicação)
1. 0 duplicatas e 0 quase-duplicatas entre conjuntos (similaridade TF-IDF e revisão humana).
2. Polaridade dos julgamentos entre 45% e 55%, sem padrão sequencial detectável.
3. Arquivos de respondentes sem `competencia`, `categoria`, `dificuldade`, gabaritos ou campos-pista.
4. Recálculo independente de todos os valores numéricos.
5. Hashes SHA-256 de cada pacote publicados apenas no registro privado.
6. Auditoria de vazamento com controle positivo do detector (como feito na V1).
