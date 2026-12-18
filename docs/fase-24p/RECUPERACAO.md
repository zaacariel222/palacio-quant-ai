# Validação da autorrecuperação com processos reais — Fase 24-P (Missão 3)

As simulações das fases 24-N/24-O usavam relógio simulado e ações simuladas. Aqui os testes (`tests/test_fase24p_recuperacao.py`, 8 testes; `tests/test_fase24p_integracao.py`) usam **processos Python reais** numa pasta temporária descartável: `research/fase24/excelencia_24p/worker_homologacao.py`
roda ciclos do ambiente de homologação e é morto de verdade. Só foram encerrados processos criados pelo próprio teste. Nada tocou a VPS, a produção, a rede ou credenciais.

## O que foi interrompido e o que se comprovou
| Interrupção real | Resultado verificado |
|---|---|
| `os._exit(137)` (sem limpeza, equivale a `kill -9`) **antes** do pipeline | reinício reprocessa o ciclo **uma** vez; 3 ciclos = 3 reuniões únicas |
| idem **depois** de gravar a reunião e **antes** de concluir | reinício **reconhece a reunião no banco** e não reprocessa (`recuperado`); 0 reuniões duplicadas, ≤ 1 execução simulada |
| **kill externo** pelo PID, com o processo parado no meio do ciclo | idem; reunião e auditoria íntegras |
| checkpoint **apagado** (inclusive `.bak`) | todos os ciclos antigos viram `recuperado` pelo banco; nenhuma reunião, ordem ou execução nova |
| checkpoint **truncado** | não quebra; o ciclo seguinte segue normal |
| queda depois de concluir | memória experimental (cadeia de hashes), auditoria e incidentes continuam íntegros |
| janela de idempotência de **3 chaves**, 10 ciclos | `idem.json` guarda só 3 chaves; reapresentar os ciclos 0–5 (chaves expiradas) → todos `ignorados` pela **marca-d'água**, banco idêntico |

## Janela limitada das chaves de idempotência (três camadas)
1. **Chaves recentes** (`Idempotencia`, até 500; no teste 3): barram repetição imediata. Têm janela de propósito, para o estado não crescer sempre.
2. **Marca-d'água por (ativo, intervalo)**: o último candle já processado (um número por par). Evento com candle **anterior ou igual** à marca é recusado como "evento antigo", mesmo com a chave já fora da janela.
3. **Banco como fonte da verdade**: antes de processar, procura a reunião da mesma hora/ativo na trilha de auditoria; além disso, a corretora simulada já recusa ordem com a mesma `dedupe_key`.
O teste `test_idempotencia_sozinha_repete_depois_da_janela...` mostra, **de propósito**, que o componente isolado repetiria o efeito depois da janela — por isso as camadas 2 e 3 existem.
**Limite:** se checkpoint **e** banco forem perdidos, não há memória de nada; isso é perda de dados, não falha de idempotência (backups: plano de implantação).

## Agentes sob demanda sem chamadas pagas
SUPERVISOR/CHALLENGER/STRATEGIST/MAGNUS só rodam em oportunidade; sem sonda ficavam "degradados" até a próxima oportunidade (limitação documentada na 24-N). Agora:
- A recuperação confirma o **canal** com a verificação **gratuita** do provedor (lista de modelos), nunca com uma chamada de análise.
- Teste: provedor falhando (HTTP 529) → o ciclo faz as chamadas normais, a recuperação roda e **o número de chamadas pagas não aumenta** (`test_recuperacao_do_conselho_usa_sonda_gratuita...`). A pausa do gateway após 3 falhas seguidas (6 h) continua barrando novas chamadas (`test_conselho_recuperacao_apos_falha_e_pausa...`).
- **Limite:** a sonda prova que o provedor responde, não que a resposta de análise será válida.

## Defeitos encontrados e corrigidos nesta missão
| # | Defeito | Correção |
|---|---|---|
| 1 | Reiniciar depois de gravar a reunião e antes de marcar o ciclo → reprocessamento | estado `iniciado` + reconciliação pelo banco |
| 2 | Evento antigo cuja chave saiu da janela seria reprocessado | marca-d'água por (ativo, intervalo) |
| 3 | Erros de provedor `HTTP 5xx/429` e "orçamento esgotado" eram diagnosticados como **causa desconhecida** (iriam para o engenheiro) | diagnóstico: 5xx/429 = transitório; orçamento = cota esgotada (sem ação autônoma) |
| 4 | ORACLE blindado sem trava na contabilização do gasto | trava (RLock) em `OracleBlindado.atualizar` |

## Não coberto (dito às claras)
Queda de energia/disco cheio reais; Linux (semântica de `fsync` e de `os.replace` foi testada só no Windows desta máquina); rede real; concorrência entre **dois processos** escrevendo o mesmo banco; Telegram real.
