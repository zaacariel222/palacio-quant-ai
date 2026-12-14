# Trabalhador contínuo (24/7) — Fase 06.3

Somente simulação. Nada aqui envia ordem, lê credencial financeira ou altera o motor de risco.

## Há dois processos contínuos diferentes

| Processo | Código | Função | Estado de produção |
|---|---|---|---|
| **Serviço oficial** (API + trabalhador do escritório) | `src/palacio` (`python -m palacio worker`), `docker-compose.yml` da branch `integration/implantacao` | Agentes, reuniões, carteira simulada, eventos do 3D | Preparado e testado na CI com Docker, PostgreSQL e Redis. **Não implantado.** |
| **Trabalhador de pesquisa prospectiva** | `research/fase06/ops/worker.py` + `research/fase063/operacao/` | Previsões registradas antes do período, carteiras de papel das regras congeladas, relatórios por horizonte | Rodou só no computador do proprietário, de forma manual. **Ainda não é independente.** |

Hoje **nenhum dos dois roda independente** do Claude, da Muse, da Lovable ou do computador do proprietário. Para isso é preciso uma VPS, e a contratação e a implantação externa dependem de autorização específica, que não foi dada. Os arquivos para uma instalação reproduzível estão prontos: ver `VPS_INSTALLATION_GUIDE.md`.

## O que foi implementado e testado (pesquisa prospectiva)

| Requisito | Como | Teste |
|---|---|---|
| Trabalhador persistente | Laço por hora, 2 min depois do fechamento do candle | Execução real (ver `FORWARD_TESTING_STATUS.md`) |
| Reinício automático | `restart: unless-stopped` (Docker) ou `Restart=always` (systemd) | Não testado aqui: sem Docker local |
| Instância única | Trava de arquivo do sistema operacional (`trabalhador.lock`); um segundo processo sai com código 3 | `test_instancia_unica`, `test_instancia_unica_entre_processos` |
| Verificação de saúde | `worker.py --saude`: código 0 se o batimento tem menos de 2 h e o estado é ok | `test_saude`, `test_saude_pela_linha_de_comando` |
| Monitoramento e alerta de indisponibilidade | `operacao/vigia.py`: um alerta por mudança de estado. Sai da máquina só se o proprietário definir `PALACIO_ALERTA_WEBHOOK`. | `test_vigia_alerta_uma_vez_por_mudanca`, `test_alerta_so_sai_com_webhook_do_proprietario` |
| Recuperação por checkpoint | `checkpoint.json` atômico (arquivo temporário + rename); horas pendentes da fila processadas ao voltar | Testes da Fase 06.1 + ensaio sobre a cópia restaurada |
| Fila persistente e processamento sem duplicidade | Tabela `fila` (uma tarefa por hora, até 5 tentativas). `INSERT OR IGNORE` nos passos. Previsão única por (configuração, alvo). | `test_trabalhador_nao_duplica_previsao_nem_passo` |
| Registro de falhas | `falhas.jsonl` + auditoria encadeada por hash (`auditoria.jsonl`) | `test_saude`, `test_registro_auditavel_detecta_adulteracao` |
| Controle de consumo | `consumo.json`: requisições e bytes por dia UTC. Acima do limite (padrão 2000 requisições / 200 MB) o download para, falha fechado e gera alerta. | `test_consumo_limita_e_zera_no_dia_seguinte` |
| Rotação de logs | `trabalhador.log` 5 × 5 MB; Docker `json-file` 5 × 10 MB | `test_log_rotativo` |
| Backup automático e restauração | `operacao/backup_pesquisa.py`: pacote verificável (`preservacao.py`), conferido logo após criar, retém os 14 mais recentes | `test_backup_verifica_retem_e_restaura` |

Total: 22 testes em `research/fase063` (operação + preservação), todos passando.

## Correção feita no caminho

O download parava um candle antes do necessário (`start < now - 1h` em vez de `<=`). Efeito: o trabalhador ficava 1 hora atrasado. Não havia risco de previsão retroativa, porque o banco recusa previsão gravada depois do início do alvo. Mesmo assim o atraso foi corrigido.

## Limites conhecidos

- O backup local não protege contra perda do disco da VPS. A cópia para fora é tarefa do proprietário (ver checklist).
- `restaurar_na_vps.sh`, o Dockerfile e o Compose da pesquisa **não foram executados**: não há Docker nesta máquina. O teste `test_arquivos_de_implantacao_sao_coerentes` confere a estrutura (serviços, reinício, rotação, ausência de segredos, arquivos copiados que existem).
- Enquanto não houver VPS, o teste prospectivo depende de alguém rodar o trabalhador. Nas horas em que ele não roda, o teste **não registra previsões**. Essas horas não são preenchidas depois, porque seria previsão retroativa.
