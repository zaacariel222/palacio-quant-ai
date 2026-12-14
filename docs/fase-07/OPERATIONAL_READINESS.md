# OPERATIONAL_READINESS — PALÁCIO QUANT AI (Fase 07, 14/12/2026 15:08 UTC)

**Modo:** somente simulação.
- `real_money:false`, nenhuma chave de corretora;
- IA paga desligada (`PALACIO_AI_MAX_DAILY_USD=0`);
- nenhuma exposição pública: só a porta 22 escuta na internet;
- DNS não alterado.

**Legenda:** ✅ comprovado (com evidência) · ⏳ em andamento · ❌ não feito / bloqueado · 🔒 aguarda decisão do proprietário

## 1. Funcionamento contínuo

| Item | Estado | Evidência |
|---|---|---|
| Ciclo das 15:00 UTC | ✅ | BTC `2f1e1b19…` e ETH `6beb15d3…`, 20 de 24 agentes ok, WAIT (MAGNUS sem IA), 0 repetidas. Ver `evidencia/estado_1506.txt` e `reunioes_1506.jsonl` |
| Servidor em `ebeb631` (CI verde, run 49309352063) | ✅ | `evidencia/atualizacao_ebeb631.txt`. Antes e depois idênticos: reuniões 4, checkpoints, memória 84, fila da pesquisa 13, previsões 6; heartbeat `versao=ebeb631 estado=ok` |
| Reinício controlado sem perda nem duplicação | ✅ | `docs/fase-06-4/evidencia-vps/estado_antes_reinicio.txt` e `estado_depois_reinicio.txt` |
| Continuidade de 24 h | ⏳ | Começou às 14:05 UTC. Registro horário automático em `/var/log/palacio-continuidade.log` (:15 de cada hora) e consumo a cada 10 min em `/var/log/palacio-recursos.jsonl`. **Só pode ser declarada depois das 14:05 UTC de 15/12** |
| Consumo | ✅ até agora | ~0,98 GB de 7,9 GB, swap 0, disco 6%, carga < 0,1, 0 reinícios automáticos |
| Não depende do PC do proprietário | ✅ | O trabalhador de pesquisa local foi encerrado às 14:20:55 e o do VPS processou as horas seguintes. Ciclos das 14:00 e 15:00 rodaram no VPS. O beta local que ainda roda no PC usa **outro banco** e serve só para teste de contas |
| Backup externo sem contratação | ✅ testado | `infra/puxar_backups.ps1` copia dump PostgreSQL, carteiras e pesquisa para o PC, conferindo sha256. Teste às 14:56: 2 arquivos conferidos (carteiras: nenhuma ainda). Agendamento no PC: 🔒 |
| Restauração dos backups | ✅ | Dump PostgreSQL e pacote de pesquisa restaurados em ambiente isolado com contagens iguais (Fase 06.4). Carteiras: teste automatizado (`tests/test_fase064_backup_contas.py`) |

## 2. Frontend integrado

| Item | Estado | Evidência |
|---|---|---|
| Túnel SSH privado → API do VPS | ✅ | `127.0.0.1:8001` → VPS `127.0.0.1:8000`. `/health` ok; rota privada sem login → 401. CORS aceita só o domínio oficial e a origem local de teste `127.0.0.1:5174`, a remover ao publicar |
| Supabase oficial | ✅ | Frontend de teste (porta 5174) usa o projeto oficial |
| Validação das 2 contas, isolamento, WebSocket, cartões e painel | 🔒 | **Requer que o proprietário entre com cada conta** no navegador do app (http://127.0.0.1:5174). Não digito senhas |
| Carteira única (sem duplicidade local/backend) | ✅ código e testes | Frontend `claude/fase-07-carteira-unica` (`004f32c`): com conta conectada, Carteira, Operações e Ordens mostram só o backend, e o simulador do navegador recusa ordens. 72/72 testes, `tsc` limpo. Falta verificar no navegador com login |
| Demonstração pública independente | ✅ testes | Sem login, nada muda (teste `sem_acesso`) |

## 3–4. Agentes e IA

- Auditoria individual: `AUDITORIA_AGENTES_FASE07.md`.
  - Os 4 dependentes de IA (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS) estão desconectados.
  - 20 de 24 estão ok no VPS.
  - Redundâncias apontadas: TREND/CHRONOS, GUARDIAN/CAPITAL/SHIELD, ATLAS/SENTINEL.
  - Memória gravada por 20 agentes que ninguém lê.
- Arquitetura de consumo e simulação: `ARQUITETURA_IA.md` + `research/fase07/custo_ia.py`.

  | Cenário | Custo em 30 dias | Cabe nos tetos? |
  |---|---|---|
  | Atual | US$ 83 | Não |
  | Contexto resumido | US$ 44 | — |
  | Por evento + resumo | US$ 16,6 | Sim |

  Os eventos ocorrem em 37,7% das horas, medidos em 9.587 h reais.
- **Ativar IA: 🔒** exige autorização de gasto e a implementação prévia dos componentes 1–4.

## 5. Memória e aprendizado

- ✅ `research/fase07/avaliacao_decisoes.py` (3 testes). Para cada decisão registra:
  - correta, incorreta, oportunidade perdida, proteção ou neutra, contra o preço de 1 h e 4 h depois;
  - o motivo do prejuízo;
  - o regime (alta, baixa, lateral).
- Aplicado às 14 decisões do beta (todas WAIT). Em 1 h:

  | Classificação | Decisões |
  |---|---|
  | Proteção | 3 |
  | Neutra | 9 |
  | Pendente | 2 |

  Em 4 h houve 1 oportunidade perdida. **Amostra irrelevante: não permite conclusão.**
- Nada é promovido automaticamente ao motor oficial: o script só lê.
- **"100 arquivos obrigatórios": ❌ indefinido.** Não recebi lista de arquivos obrigatórios. Por isso **não declaro cobertura completa de nada**.
  - Os conjuntos efetivamente processados foram, cada um com contagem comprovada:
    - 14 + 4 reuniões;
    - 9.587 h de candles por ativo;
    - 13 itens da fila de pesquisa.
  - Se existir uma lista, ela deve ser fornecida para a verificação item a item.

## 6. Pesquisa de rentabilidade

- ✅ O relatório prospectivo compara a regra com estas referências, todas com os mesmos custos:
  - caixa (0%);
  - comprar e manter;
  - exposição equivalente;
  - **sorteio aleatório**: 1000 sorteios com as mesmas posições embaralhadas, mostrando em que percentil a regra fica (`02664c0`).
- Estratégias simples de tendência: são as próprias configurações sob teste (tendência 1d SMA 20/50, regime 4h SMA 200).
- **Resultados separados:**

  | Tipo | O que é | Estado |
  |---|---|---|
  | Histórico | Fase 06.x, já consultado | Nunca apresentado como inédito |
  | Prospectivo | Previsões feitas antes do preço | 6 previsões, 2 resultados, todos os horizontes "não transcorrido". **Inconclusivo** |
  | Simulado | Carteiras de pesquisa | Patrimônio 10.000 = sem operações ainda |
- Nenhuma operação foi forçada. Critérios e amostra mínima inalterados.

## Decisões pendentes do proprietário (🔒)

1. Entrar com as 2 contas no navegador do app (http://127.0.0.1:5174) para eu validar isolamento, WebSocket e painéis contra o VPS.
2. Agendar `puxar_backups.ps1` no PC (Agendador de Tarefas) e escolher a pasta de destino.
3. Autorizar ou não gasto de IA (e qual teto) depois que os componentes 1–4 forem implementados.
4. Fusão ou não das redundâncias de agentes.
5. DNS e publicação: não autorizados; nada foi feito.
