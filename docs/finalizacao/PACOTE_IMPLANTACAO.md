# Pacote de implantação (preparado, não executado)

## Versões
| Componente | Em produção | Alvo |
|---|---|---|
| Backend `/opt/palacio-quant-ai` | `82f58e3` | último commit aprovado de `claude/finalizacao-seguranca` (CI verde desse commit) |
| Frontend | ≈ `b6d9d48` | último commit aprovado de `claude/integracao-parada` / `main` |

Implanta-se o **commit final inteiro**, não uma seleção: um recorte só com as correções não foi montado nem testado.
`82f58e3..alvo` tem 89+ commits, a maioria documentos e laboratório. Os que mudam código de execução estão no anexo.
Arquivos antigos alterados: `service.py`, `orchestrator/pipeline.py`, `contas.py`, `exchange/contas_testnet.py`, `api/app.py`, `ai/gateway.py` e outros menores.
Dependências Python: iguais (`pyproject.toml` sem mudança). Compose e Caddy: sem mudança. Postgres: sem migração nova.

## Quando
- **Depois de 15/01/2027 (fim do teste oficial).** A implantação reinicia o trabalhador e mudaria o sistema em teste.
- A VPS **expira em 14/01/2027 13:24 UTC, antes disso**: renovar é pré-requisito.
- A sombra do núcleo usa a imagem `palacio-quant-ai:latest` (código congelado em `/var/lib/palacio-24k`, mas Python e bibliotecas da imagem). Reconstruir a imagem muda o ambiente dela. Sombras V3 e V4 usam `palacio-pesquisa`: não são afetadas. V3 prospectivo começa em 04/01/2027.

## Compatibilidade com a VPS (lida em 19/12)
2 vCPU, 7,9 GB (6,2 disponíveis), 77 GB livres. 15 contêineres em 3 projetos.
- `research/fase063/deploy/configs.json` está modificado no servidor e `.env.bak-fase23` é arquivo solto: **nunca usar `git reset --hard` nem `git clean`**. O alvo não altera `configs.json`.
- **SaveFlow: não encontrado** na VPS (arquivos, contêineres, volumes), nem nos sites da hospedagem Hostinger, nem como projeto Supabase visível. Onde roda: NÃO VERIFICADO. Esta implantação não toca nesses lugares.
- Outros na VPS: `/opt/palacio-binance`, projetos `deploy` (pesquisa) e `palacio-laboratorio`: não entram nos comandos abaixo.
- O proxy (portas 80/443) é do próprio Palácio e não precisa reiniciar.

## Sombras e testes: datas (confirmadas em 19/12)
| Item | Início | Fim / avaliação mínima | Depende de |
|---|---|---|---|
| Teste oficial | 16/12/2026 | avaliação a partir de 15/01/2027 00:00 UTC; com menos de 20 operações, extensão de ≈72 dias (≈ 26/02) | produção intocada |
| Sombra do núcleo | 18/12/2026 | 17/01/2027 (30 dias) | **imagem `palacio-quant-ai:latest`** + código em `/var/lib/palacio-24k` |
| Sombra V3 | 04/01/2027 | ≥180 dias e ≥30 operações (≈ 03/07/2027 ou depois) | imagem `palacio-pesquisa` |
| Sombra B (observação) | 11/01/2027 | 60 dias (≈ 12/03/2027) | imagem `palacio-pesquisa` |

A VPS precisa existir pelo menos até julho de 2027 para a sombra V3; renovar só um mês não basta.

## Ambiente congelado
A sombra do núcleo roda `palacio-quant-ai:latest` (imagem `sha256:91ac394c4647…`, de 16/12) com o código montado só para leitura.
O código está congelado; Python e bibliotecas vêm da imagem. Estratégia:
1. Não construir na produção e não mover a etiqueta `:latest` até 17/01.
2. Guardar a imagem com nome fixo: `docker tag palacio-quant-ai:latest palacio-quant-ai:congelada-91ac394c` e `docker save` para fora da VPS (precisa de autorização).
3. Construir a imagem nova fora da VPS, a partir do commit aprovado, e levá-la com `docker save` / `docker load`, com a etiqueta do commit.
4. Implantar com `infra/docker-compose.release.yml` por último e `--no-build`. Nunca publicar `:latest` nova.
5. Não usar `docker image prune` nem `docker system prune` enquanto houver sombra.
`palacio-pesquisa` (V3 e B) pertence ao projeto `deploy` e não entra nesta implantação.
Não ensaiado: não há Docker no PC do fundador; o primeiro ensaio deve ser num ambiente descartável.

## Antes
1. CI verde nos dois commits; auditoria sem achado grave aberto.
2. Teste oficial avaliado (ou extensão decidida: se estendido, a implantação espera).
3. Backup do dia copiado para fora; `.env` guardado fora da VPS; restauração testada.
4. Anotar contagens de posições, ordens e cadeia de auditoria; `git rev-parse HEAD`.
5. `docker tag palacio-quant-ai-frontend:latest palacio-quant-ai-frontend:pre-final`; `docker tag palacio-quant-ai:latest palacio-quant-ai:pre-final`.
6. Imagens novas carregadas com etiqueta de commit; `config` do compose conferido.

7. Conferir que nenhuma carteira de Testnet tem ordem `nao_enviada` antiga: pela regra nova ela suspende compras e para a conta até ser conciliada.

## Ordem
Sempre com os cinco arquivos (`docker-compose.yml`, `infra/docker-compose.vps.yml`, `infra/docker-compose.frontend.yml`,
`infra/docker-compose.sombra.yml`, `infra/docker-compose.release.yml`) e `up -d --no-build --no-deps`:
`api` → conferir `/health` → `worker telegram` → `frontend`. `backup-contas` por último.
`git checkout <alvo>` atualiza os arquivos de configuração (nunca `reset --hard` nem `clean`).

## Depois
- `/health` ok; 11 contêineres do projeto no ar; trabalhador ativo.
- Cadeia de auditoria íntegra; mesmas carteiras e posições; nenhum pedido novo na Testnet sem decisão.
- Tela: estado confere com o servidor no computador e no celular. **Não acionar a parada em produção para testar**: isso é feito em ambiente isolado.
- Sombras rodando no horário seguinte.

## Interromper se
Build falhar; `/health` não voltar em 5 min; cadeia de auditoria quebrada; carteira ou posição diferente; ordem repetida; erro em laço no trabalhador; memória disponível abaixo de 1 GB.

## Rollback (meta: 10 min, estimada, não medida)
Nesta ordem. A versão antiga **não pode subir** antes do passo 3: ela enviaria a ordem e falharia ao registrá-la.
1. Antes de trocar o código, guardar fora do repositório o que não existe em `82f58e3`:
   `mkdir -p /root/rollback && cp infra/reverter_execucoes.py infra/docker-compose.release.yml /root/rollback/`
   e definir, na mesma sessão de terminal usada até o fim (o `release.yml` exige as duas em qualquer comando):
   `export PALACIO_RELEASE=pre-final PALACIO_FRONT_RELEASE=pre-final`
2. Conciliar vendas com resultado desconhecido (o código antigo não as trata) e parar quem grava nos bancos:
   `docker compose <os cinco -f> stop api worker telegram backup-contas`
3. Reverter os bancos Testnet, que estão no volume de dados (nome em `docker volume ls`, termina em `palacio-data`):
   ```bash
   docker run --rm -v <VOLUME>:/app/data -v /root/rollback/reverter_execucoes.py:/tmp/reverter.py:ro \
     --entrypoint python palacio-quant-ai:pre-final /tmp/reverter.py /app/data/contas/testnet
   ```
   Cada conta precisa aparecer como `revertido` ou `nada a fazer`.
   * `ERRO` ou `NÃO REVERTIDO` (nessas contas nada mudou): **não** subir a versão antiga. Religar a versão atual
     (`docker compose <os cinco -f> up -d --no-build --no-deps api worker telegram backup-contas`) para o stop-loss
     voltar, e só então investigar. Se outras contas já tinham sido revertidas, a versão atual as migra de novo ao abrir.
   * `AVISO` (o script termina com código 1): o banco **foi** revertido e pode-se seguir, mas a versão antiga não
     conhece a conciliação de caixa e vai manter essa conta parada, sem como retomar. Antes de seguir, conferir as
     posições dela na corretora e protegê-las por lá.
4. `git checkout 82f58e3`, devolver o arquivo que não existe lá (`cp /root/rollback/docker-compose.release.yml infra/`)
   e repetir a ordem acima.
5. Banco: não restaurar por padrão (sem migração no Postgres). Restaurar só com dado corrompido.

Voltar reabre os defeitos de parada e stop-loss. **Este roteiro não foi ensaiado** (não há Docker no PC do fundador).

## Anexo: commits que mudam código de execução (ordem de aplicação)
```
3fd9385 24-J: correções operacionais (fora da produção)
67a9e0a 24-J: núcleo experimental de 6 módulos, validação operacional e comparador
e8d26a6 24-M: ORACLE otimizado, memória, pesquisa, conselho e pré-registro (antes das execuções)
d507b20 24-M: avaliação de agentes, registro histórico, triagem x Haiku, custos, painel e testes
fdfb52e 24-M: resultado A/C/D pré-registrado, laboratório corrigido, centro de treinamento, evolução contr
67edde4 24-M: fichas dos 24 agentes, supervisor de saúde simulado, revisão de qualidade (trava, reinício, f
fed11a1 24-N: monitor de saúde, recuperação controlada, contratos, SENTINEL/ORACLE blindados, alertas, supe
1ab0fb9 24-O: níveis de autonomia, parada independente, memória de incidentes, autorrecuperação, engenheir
45905cd 24-N: janela limitada de idempotência e histórico, simulações de 24 h, 7 d e 30 d
33233b7 24-N: verificação dos 24 agentes e documentos (resiliência, saúde, testes de falhas, implantação
7425878 24-O: documentos, fonte única de segredos
b3afca3 24-M/N/O: relatório geral, auditoria integrada, guarda de isolamento ampliado
c739404 24-P: excelência dos agentes e validação integrada (homologação experimental)
1af03df 24-Q: aprimoramento dos 13 agentes, 17 testes executados, resiliência ampliada
9d186d0 24-R: workflow de validação Linux (somente testes), imagem descartável do sandbox e validador de co
278dd20 24-R: validação Linux, bateria de inteligência com dados reais, detectores, otimização SQLite exp
1e3a03e Fase 24-S: integridade operacional, laboratório cognitivo e modo sombra (laboratório)
35978ef Fase 24-T: bateria cognitiva complementar, execução paga controlada (não executada) e prontidão da
5551d71 24-T: livro de gastos com cadeia de hash e verificador, chave por entrada protegida, parcela diária d
2c88f9b 24-T: assistente local de execução, pasta persistente, virada de dia UTC, teto diário antes/depois
896c977 24-T: teto de saída 700, refaz respostas cortadas preservando as originais, intercala dimensões
32cf73a 24-U: verificadores, hierarquia, memória, aprendizado, academia histórica, documentos e plano de con
28cb49f 24-T: parcela de US$ 0,30 autorizada somente para o dia 19/12 UTC; demais dias seguem em US$ 0,03
2e46938 24-T: auditoria cognitiva final (780 respostas reais); falhas de rede deixam de contar como concluída
6a1c66a 24-T: retomada robusta (espera entre falhas, impede suspensão, isola gravação incompleta)
6fa2403 24-U: calculadora determinística, revisor v2, conselho, memória de erros, hipóteses históricas e r
20e3c9d 24-T: parcela de 0,33 autorizada pelo fundador somente para 2026-12-19 UTC
1bf8397 24-U: experimento A–F pré-registrado, calculadora v2, instruções v2, memória controlada e instit
acc6eab 24-V: critérios de excelência dos 24 agentes, fixados antes de qualquer medição
bfee7f1 24-V: diário por agente, fichas dos 24, hierarquia medida por nível, biblioteca de cenários e relat
d447d1b 24-W: protocolo e critérios dos três agentes e centro de treinamento, fixados antes das versões V2
7d9cb4c 24-W: NEURAL V2, TREND V2 e VOLUME V2 (experimentais, antes da auditoria) e memória de erros
9cf646a 24-W: auditoria independente, correções (memória de erros e teste de causalidade), TREND V2 reprova
de0365a 24-X: segunda auditoria da memória, NEURAL/VOLUME/TREND V3 e finalização do produto (antes da audit
db85695 24-X: auditoria final e correção de G1, M1, M2 e M3 nas carteiras de conta
9918392 Finalização: parada de emergência ponta a ponta e auditoria do backend (experimental)
717c8fa Correções da revisão independente (G1, M1-M3) e documentos da finalização
```
