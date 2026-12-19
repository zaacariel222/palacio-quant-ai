# Backup externo autônomo (19/12/2026, somente simulação)

Nada foi instalado, a tarefa do Windows não foi alterada e nada foi transferido da VPS.

## 1. Por que as cópias de 17/12 e 19/12 pararam

Fontes, só leitura: `copia.log`, `Get-ScheduledTask`, logs do Windows (System, PowerShell, Wi-Fi). O histórico do
Agendador (`TaskScheduler/Operational`) está **desativado**, e o log do PowerShell só começa em 18/12 15:54.

### 17/12

| Comprovado | Fonte |
|---|---|
| O PC estava suspenso das 14:13 até 17:06; não houve execução às 16:00 | Kernel-Power 42 e Power-Troubleshooter 1 |
| A execução atrasada registrou só o banco, às 17:12:53, sem a linha `fim` | `copia.log` |
| O Wi-Fi reconectou às 17:10:33 e 17:10:49, pouco antes | WLAN-AutoConfig |
| Carteiras e pesquisa de 17/12 chegaram em 18/12 | `copia.log` |

**Causa da interrupção: não determinada.** A suspensão explica o atraso, não a parada (não há nova suspensão
depois das 17:12). Código de saída desse dia: desconhecido.

### 19/12

| Comprovado | Fonte |
|---|---|
| Início 16:00:06; último registro 16:00:27 (banco), mais lento que o usual (21 s) | evento 400 e `copia.log` |
| Não há o evento 403 (encerramento normal do PowerShell), que existe em 18/12 | log do PowerShell |
| Resultado `0xC000013A`: processo encerrado por sinal de console (Ctrl+C, janela fechada, logoff) | `Get-ScheduledTaskInfo` |
| Nenhum evento de suspensão, desligamento ou rede perto das 16:00 | log System e Wi-Fi |
| Nenhum arquivo de carteiras de 19/12, nem pela metade, ficou no PC | pasta `contas/` |

**Hipótese principal, não comprovada:** a janela da tarefa foi fechada. A tarefa roda na sessão do usuário com
`-WindowStyle Hidden`; no Windows 11, quando o Terminal é o console padrão, essa opção pode deixar uma janela visível,
e fechá-la produz exatamente esse código. Nada registra quem ou o quê a fechou.

### Fraquezas do script atual que permitem o silêncio (lidas no código)

* Se o processo morre ou uma exceção ocorre, nada registra a falha nem avisa.
* Sem repetição: a próxima tentativa é no dia seguinte.
* O `scp` grava direto no nome final; um arquivo pela metade parece um backup até a próxima conferência de hash.
* A limpeza apaga por idade, mesmo que o servidor tenha parado de gerar backups.

## 2. Versão experimental

`infra/copia_externa.ps1` (o script atual e `infra/puxar_backups.ps1` não foram alterados).

| Requisito | Como |
|---|---|
| Retomada automática e idempotente | só baixa o que falta ou diverge; a tarefa repete de hora em hora; trava contra duas execuções |
| Parcial nunca conta | baixa em `.parcial`, renomeia só com o sha256 conferido |
| Ausentes | `estado\faltando.txt`; listagem vazia ou backup com mais de 30 h no servidor é falha |
| Confirmação | `estado\concluido.json`, gravado só com tudo presente e conferido |
| Alerta local | `ALERTA-copia.txt` (pode ir para a Área de Trabalho), balão opcional; `-SoVerificar` pega a execução morta |
| Interrupção anterior | o marcador `em_andamento.json` é detectado e registrado |
| Limpeza | só após cópia completa; guarda no mínimo 14 por tipo e nunca o que o servidor ainda tem |
| Restauração | opção `-Python`/`-ScriptEnsaio` (carteiras e pesquisa); banco em `PERDA_TOTAL.md` |
| Segredos | endereço do servidor não vai para registro nem alerta; nenhum `.env` é copiado |

Testes: `tests/test_copia_externa.py`, 8 casos com servidor falso local, incluindo o processo morto no meio de um
download. Só rodam no Windows (no CI Linux são pulados). Uma execução com cópias reais deste PC como servidor falso,
com teste de restauração, terminou `ok`. **Não testado:** contra a VPS real, pelo Agendador, o balão na tela.

### Instalação (para o dono executar; não executado)

Na raiz do repositório, em PowerShell. Troque `SEU_IP`.

```powershell
$d = "$env:USERPROFILE\Palacio-backups"
Copy-Item .\infra\copia_externa.ps1 $d
$base = "--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$d\copia_externa.ps1`" -Destino `"$d`" -PastaAlerta `"$([Environment]::GetFolderPath('Desktop'))`" -Notificar"
$copia = New-ScheduledTaskAction -Execute conhost.exe -Argument "$base -Servidor root@SEU_IP -Chave `"$env:USERPROFILE\.ssh\palacio_vps`" -PularSeConcluidaHaMenosDe 3"
$dia = New-ScheduledTaskTrigger -Daily -At 16:00
$dia.Repetition = (New-ScheduledTaskTrigger -Once -At 16:00 -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Hours 8)).Repetition
$logon = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"; $logon.Delay = 'PT5M'
$cfg = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "Palacio - copia externa v2" -Action $copia -Trigger $dia,$logon -Settings $cfg
$vigia = New-ScheduledTaskAction -Execute conhost.exe -Argument "$base -SoVerificar"
Register-ScheduledTask -TaskName "Palacio - vigia da copia" -Action $vigia -Trigger (New-ScheduledTaskTrigger -Daily -At 12:00) -Settings $cfg
Start-ScheduledTask "Palacio - copia externa v2"
```

Depois de ver `fim: ok` em `copia.log`: `Disable-ScheduledTask "Palacio - copia dos backups"`.

* `conhost --headless` não abre janela, mas **não repassa o código de saída**: o Agendador mostrará 0 mesmo com
  falha. O sinal válido é `ALERTA-copia.txt` e `concluido.json`.
* `-WakeToRun` só acorda se os temporizadores de ativação estiverem permitidos; PC desligado continua sem cópia.
* Opcional, restringir a pasta ao seu usuário: `icacls $d /inheritance:r /grant:r "${env:USERNAME}:(OI)(CI)F" "SYSTEM:(OI)(CI)F"`.

## 3. Alternativas sem o PC do fundador ligado (nada contratado)

Preços são de memória e estão **NÃO VERIFICADOS**; confirmar antes de decidir. O volume hoje é de poucos MB por dia.

| Opção | Custo | Prós | Contras |
|---|---|---|---|
| Backup/instantâneo do próprio provedor (hPanel) | semanal costuma vir no plano; diário é pago (NÃO VERIFICADO) | zero código, imagem inteira | mesma conta e fornecedor; some com a VPS cancelada; a leitura de 19/12 não mostrou backup |
| Armazenamento de objetos (Backblaze B2, Cloudflare R2, similares), VPS envia cifrado | ~US$ 0 a 1/mês (NÃO VERIFICADO) | independente, barato, admite retenção imutável | terceiro recebe dados (cifrados); exige mudar a VPS |
| Segunda VPS pequena que puxa | ~US$ 4 a 7/mês (NÃO VERIFICADO) | mesmo script, sob seu controle | mais um servidor para manter |
| Aparelho sempre ligado em casa (mini PC, Raspberry Pi) | compra única, ~R$ 400 a 900 (NÃO VERIFICADO) | sem terceiros | mesma casa que o PC; manutenção |
| Cópia agendada no GitHub Actions | dentro da cota gratuita (NÃO VERIFICADO) | nada a comprar | dados e chave da VPS num terceiro; **não recomendado** |

**Recomendação:** armazenamento de objetos com cifragem antes do envio (chave privada guardada só pelo dono),
credencial que só grava e retenção imutável, mantendo o PC como segunda cópia. Exige autorização: terceiro, mudança
na VPS e eventual gasto.

## 4. Continua em aberto

`.env`, cadeias das sombras e o restante do pacote complementar (`RECUPERACAO.md` §4) seguem **sem cópia**.
Este script não os copia. Em 19/12 faltam no PC as carteiras e a pesquisa do dia.
