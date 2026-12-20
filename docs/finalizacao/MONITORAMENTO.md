# Monitoramento independente da VPS (19/12/2026, somente simulação)

**Preparado, não instalado.** Nenhuma conta criada, nada contratado, nenhum workflow agendado, nada alterado na VPS.
Arquivos: `infra/monitor/batimento.py` e `tests/test_batimento.py`.

## 1. O que existe hoje (nada disso vigia de fora)

| Peça | O que faz | Limite |
|---|---|---|
| `GET /health` (`api/app.py:149`) | só `status`, `mode`, `real_money` | não diz o quê falhou |
| `GET /metrics` (`api/app.py:154`) | agregados Prometheus; o Caddy responde 404 para fora (`infra/Caddyfile:13`) | sem `alerts` com destino |
| `infra/alertas.sh` (cron 5 min) | API, contêineres, reunião > 80 min, disco, memória, backups | `/root/palacio-alertas.env` **não existe** na VPS: sozinho só grava em arquivo |
| `infra/supervisao/supervisao.py` (timer 5 min) | repassa o anterior e verifica integridade, orçamento, duplicidade; envia Telegram | roda na própria VPS |
| `resiliencia/supervisor_independente.py` | lógica de detecção | só em testes; não está instalada |

Se a VPS cair, expirar ou perder a rede, **hoje ninguém é avisado**.

## 2. Desenho: batimento que sai da VPS (dead man switch)

```
VPS (timer 5 min): batimento.py, só leitura -> POST com "nome=estado" -> vigia externo -> e-mail ao dono
                                                                         (e avisa se o POST NÃO chegar)
```

Não abre porta, não cria endpoint, não usa token do Palácio. O vigia recebe só nomes de verificações e estados
(`ok`, `atencao`, `falha`, `desconhecido`, `nao_suportado`): nenhum valor, ativo, saldo ou texto de erro (testado).
A URL do check é o único segredo; fica em arquivo do root (600) e o script nunca a imprime.

| Pedido | Verificação (grupo) | Critério |
|---|---|---|
| Servidor fora | ausência do batimento | período 5 min, tolerância 10 min no vigia |
| Backend travado | `api`, `trabalhador` (sistema) | `/health` sem resposta ou diferente de `ok`; laços `worker`/`monitor` mudos há 90 s |
| Banco indisponível | `banco` (sistema) | `SELECT 1` falha |
| Agentes sem responder | `agentes` (operacao) | menos de 24, algum em erro, ou sem rodar há 2 h 05 (os 4 sob demanda só por erro) |
| Reuniões atrasadas | `reunioes` (operacao) | última há mais de 80 min, ou 3+ com falha técnica em 6 h |
| Falhas repetidas de IA | `ia_falhas` (operacao) | 3+ chamadas `falha`/`formato_invalido` em 6 h |
| Stop-loss suspenso | `protecao_sistema`, `protecao_testnet` (protecao) | laço do stop-loss com erro; Testnet divergente, `protecao_falhando` ou ordem a conciliar; parada ativa = `atencao` |
| Orçamento perto do limite | `orcamento_ia` (custos) | 80% de US$ 0,50/dia ou US$ 5/mês |
| Falha de backup | `backup`, `backup_externo` (custos) | dumps com mais de 26 h; estado do monitor local velho = `desconhecido` |

`protecao_falhando` e `a_conciliar` são lidos direto dos SQLite das contas (`mode=ro`); `/api/binance-testnet/status`
exige login de cada pessoa e por isso não é usado. **Na versão instalada (82f58e3) `protecao_falhando` não existe**: o
check responde `nao_suportado` (ainda acusa divergência da reconciliação) até o código novo ser implantado.
`desconhecido` dispara alarme (falha fechada); `nao_suportado` só aparece no corpo.

Um check por grupo: o vigia avisa na mudança de estado, então um check único esconderia a segunda falha.

## 3. Quem vigia

Limites lidos nas páginas oficiais em 19/12/2026.

| Opção | Gratuito | Observação |
|---|---|---|
| **Healthchecks.io** (recomendado) | 20 verificações, 100 registros por verificação; até 5 pings/min por verificação; `/fail` avisa na hora | 4 aqui + 2 do backup = 6. Canais de aviso do plano gratuito (e-mail, Telegram): **NÃO VERIFICADO** |
| UptimeRobot | 50 monitores, intervalo de 5 min | consulta de fora exige `/health` público (**NÃO VERIFICADO** hoje); heartbeat no plano gratuito **NÃO VERIFICADO** |
| GitHub Actions agendado | intervalo mínimo de 5 min | pode atrasar ou descartar execuções sob carga e é desativado após 60 dias sem atividade em repositório público; também exige endpoint público. Não recomendado; **nenhum `schedule` foi criado** |
| Outro aparelho próprio | zero | depende de outro aparelho ligado, o que se quer evitar |

Complemento opcional, depois que o domínio voltar a alcançar a API: um monitor HTTP em `/health` cobre o caso
"VPS de pé, mas inacessível de fora", que o batimento (só saída) não vê.

## 4. Instalação (NÃO executada; exige autorização)

1. Dono cria a conta no vigia (2FA) e 4 checks: período 5 min, tolerância 10 min.
2. Copiar `batimento.py` para `/opt/palacio-monitor/` (fora do repositório de produção).
3. `/etc/palacio-batimento.conf` (600): `PALACIO_HB_URL_SISTEMA=`, `_OPERACAO=`, `_PROTECAO=`, `_CUSTOS=`.
4. Units:
   ```ini
   # palacio-batimento.service
   [Service]
   Type=oneshot
   EnvironmentFile=/etc/palacio-batimento.conf
   ExecStart=/usr/bin/python3 -B /opt/palacio-monitor/batimento.py
   TimeoutStartSec=4min
   # palacio-batimento.timer
   [Timer]
   OnCalendar=*:0/5
   [Install]
   WantedBy=timers.target
   ```
5. Ensaiar: `--seco`, depois um envio; parar o timer e confirmar que o e-mail de ausência chega.

## 5. Testado e não testado

* `tests/test_batimento.py`: coleta sobre o esquema real do Palácio (SQLite), destino falso local, servidor fora,
  banco fora, `degraded`, atrasos, IA, orçamento, proteção da Testnet, nada sensível no corpo.
* `--seco` na VPS, pela entrada padrão do SSH (nada gravado nem enviado): todas as fontes reais responderam `ok`,
  salvo `protecao_testnet` e `backup_externo` = `nao_suportado`.
* **Não testado:** vigia externo real, entrega do e-mail, systemd, consumo na VPS e a leitura dos SQLite da Testnet em
  produção (a versão instalada não chega a essa etapa).
* Quem invadir a VPS pode forjar o batimento; ele detecta falha, não invasão.
