# Missão 6 — Modo sombra implementado e testado em laboratório (NÃO iniciado na VPS)

Pacote `src/palacio/sombra/` (isolado da produção; incluído nos guardas de isolamento dos testes 24-M e 24-P). **Nada foi instalado nem iniciado na VPS e a sombra só roda com autorização do fundador.**

## Mecanismos implementados e como foram testados (`tests/test_fase24s_sombra.py`: 18 testes)
| Requisito | Implementação | Prova |
|---|---|---|
| Isolamento da produção | pasta própria; SQLite local próprio; sem acesso ao banco de produção; `Ambiente` de homologação (adaptadores simulados) | guardas de isolamento 24-M/24-P |
| Dados reais de mercado | no laboratório: candles reais < 16/12/2026 00:00 UTC (leitor recusa a reserva — `DadosReservados`); na operação: candles fechados da fonte já usada pelo produto (**leitura apenas**) | teste de recusa; réplica real |
| Ordens simuladas c/ taxa, spread, derrapagem e latência | `livro.py`: taxa 0,10% + spread 0,04% (meio por lado) + derrapagem 0,03% ⇒ 0,15%/lado (mesmo custo de 24-M); ordem decidida no fechamento do candle *i* executa na ABERTURA de *i+1* (latência de um candle); long-only, sem alavancagem, sem vender o que não tem | 5 testes do livro |
| Registro completo de decisões | diário `decisoes.jsonl` (ação, racional, aprovação do motor de risco, ordem, sinal e status de cada agente, problemas de dados, hash dos parâmetros) em **cadeia de hash** | adulteração detectada |
| Monitoramento de recursos e parada automática | `recursos.py`: memória (teto 512 MB + crescimento 64 MB), armazenamento (500 MB), disco livre (2 GB), carga (1,9), ciclos lentos (3 seguidos > 5 s), erros (3 seguidos), dados atrasados (> 3 h). Ao disparar: grava arquivo `PARAR`, escreve evento e lança `ParadaAutomatica`; novos ciclos são recusados até o fundador remover o arquivo | testes de parada por memória, armazenamento, lentidão; **disparo REAL observado** na réplica (abaixo) |
| Recuperação após interrupção | checkpoint atômico (sha256 + `.bak`) por ciclo; marca por ativo (idempotência: candle repetido é ignorado); linhas de diário à frente do checkpoint vão para `orfas.jsonl` e o ciclo é refeito | teste de queda entre diário e checkpoint |
| Relatórios diários e auditoria por agente | `relatorio.py` → `relatorios/<dia>.json/.md` com ciclos, ações, ordens, patrimônio, custos, recursos e, por agente: ciclos, status, sinais, taxa sem dado/erro | teste do relatório |
| Comparação com estratégias de referência | caixa, comprar-e-manter (divisão igual do capital), SMA100 — todas com os MESMOS custos | testes do livro e do relatório |
| Bloqueio verificável de operações reais | (1) recusa partir se há credencial de corretora/Telegram/Supabase/chave de IA paga no ambiente; (2) bloqueia `socket.connect/connect_ex/getaddrinfo` para fora do loopback (tentativas ficam registradas em `tentativas_bloqueadas`); (3) `sys.meta_path` impede importar `palacio.exchange`, `contas`, `backup_contas`, `telegram_bot`; (4) revalidado A CADA ciclo; (5) parâmetros congelados por hash — mudar aborta | 6 testes (env, chave de IA, rede/DNS externos, loopback permitido, imports proibidos, módulos de corretora não carregados após ciclos) |

**Limite honesto do bloqueio de rede:** vale para o processo Python da sombra (monkeypatch de socket). Não impede outro processo nem código nativo que abra sockets por fora do módulo `socket`. A defesa real para a operação continua sendo **não haver credenciais** e **rodar sem acesso à rede de produção**.

## Réplica em dados REAIS (2 ativos, BTC e ETH, 1.000 candles de 1 h por ativo ≈ 42 dias anteriores à reserva; `sombra_lab/RELATORIO_REPLAY_REAL.*`)
* **2.000 ciclos, 2.000 processados, 0 abortados**; 66 ordens simuladas (ações registradas: 36 BUY e 33 CLOSE; 69 ações BUY/CLOSE contra 66 ordens: as 3 de diferença são BUY **recusadas pelo motor de risco** (`risco_aprovou=False`, sem ordem) — a IA/estratégia continua subordinada ao risco); diários com hash íntegro nos 4 arquivos.
* Recursos medidos (Windows): ciclo médio 0,34 s, máx. 0,95 s; RSS 255 → 318 MB; pasta 150 MB em 2.000 ciclos (≈ 75 KB/ciclo).
* **Resultado financeiro (DESCRITIVO, sem significância; ~42 dias de um único período de queda):** sombra −1,5% (custos R$ 2,40), caixa 0%, comprar-e-manter −15,2%, SMA100 −23,2% (custos R$ 48,7: giro alto). Isto **não** é evidência de vantagem: um período, nenhuma repetição, e o caixa (0%) venceu a sombra.
* Os agentes de IA ficam **desconectados** (STRATEGIST, SUPERVISOR: "desconectado" em 100% dos ciclos) — a sombra roda sem IA, por decisão desta fase.

## Defeitos reais encontrados pela réplica e corrigidos
1. **627 de 2.666 ciclos (24%) abortavam** com "falta cotação de posição aberta": o contexto levava só a cotação do ativo do ciclo, e o pipeline exige cotação de toda posição aberta. Corrigido (cotação do último fechamento processado de cada ativo, persistida no estado; teste de regressão). Sem a réplica real, isso só apareceria na VPS.
2. O teto de memória de 256 MB estava abaixo da linha de base do processo (255 MB) e parou o laboratório no 6º ciclo. Recalibrado para 512 MB + detecção de crescimento (64 MB). Na 1ª réplica (2.666 ciclos) o detector de vazamento **disparou de verdade** aos 64 MB; o RSS oscila (queda de 38 MB numa janela), portanto **não é vazamento comprovado**; em 14 dias (≈ 700 ciclos) o crescimento esperado é ≈ 20 MB (ESTIMADO).
3. `palacio.ai.providers` não pode ser "módulo proibido": o pipeline o importa só para definir classes. A proteção contra IA paga é a ausência de chaves + rede bloqueada.

## Protocolo de execução de 14 dias (NÃO iniciar sem autorização)
**Pré-requisitos (critérios objetivos de partida)** — todos devem ser verdadeiros e documentados:
1. Suíte completa verde local e no CI Linux (0 falhas, 0 ignorados) na branch candidata.
2. Autorização escrita do fundador para: (a) instalar/ativar o pacote **ao lado** da produção (sem mexer nos serviços existentes), (b) o contêiner/serviço separado com limites de recursos, (c) a fonte de mercado (somente leitura).
3. Ambiente da sombra sem nenhuma credencial de corretora/IA/Telegram (verificado por `Bloqueio.verificar()`, resultado anexado ao relatório do dia 0).
4. Limites do host: carga média < 1,0 e RAM disponível > 2 GB na hora da partida; Ollama não saturada (< 1 CPU média em 1 h).
5. Hash dos parâmetros registrado; V3 continua congelado; o teste oficial de 30 dias segue intacto.
**Execução:** 1 ciclo/hora/ativo (BTC, ETH), `modo="operacao"`, capital simulado R$ 500, `nice 19`, limites do `LimitesSombra`. Rotina diária: gerar relatório; verificar integridade dos diários; confirmar `tentativas_bloqueadas` = 0 (qualquer tentativa externa é incidente).
**Parada obrigatória:** parada automática disparada; diário com hash inválido; credencial detectada; carga do host acima do limite por mais de 3 ciclos; qualquer indício de efeito na produção.
**Saída (dia 14):** relatório consolidado com ciclos, ordens, custos, recursos, incidentes, comparação com referências, auditoria por agente — **descritivo, sem alegar vantagem financeira** (ver Missão 7).
**Não faz parte:** ativação de dinheiro real, promoção de estratégia, alteração de parâmetros congelados.
