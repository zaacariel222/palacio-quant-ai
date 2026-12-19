# Cópia externa EXPERIMENTAL dos backups para este computador (finalização). Sem serviço contratado.
# Só LÊ o servidor (find/sha256sum e scp dos arquivos prontos). Documentação: docs/finalizacao/BACKUP_AUTONOMO.md
#
#  * idempotente e retomável: só baixa o que falta ou diverge; pode ser repetida a qualquer hora;
#  * baixa em <nome>.parcial e só renomeia depois de o sha256 conferir;
#  * estado\concluido.json é gravado SOMENTE quando tudo o que o servidor lista está aqui e conferido;
#  * falha (ou execução anterior morta no meio) gera ALERTA-copia.txt local;
#  * -SoVerificar não usa a rede: alerta se a última cópia completa estiver velha (pega a tarefa que morreu calada);
#  * o endereço do servidor nunca é gravado em registro, estado ou alerta.
param(
  [string]$Servidor,
  [string]$Chave,
  [Parameter(Mandatory = $true)][string]$Destino,
  [string]$PastaAlerta,
  [switch]$SoVerificar,
  [switch]$Notificar,
  [string]$Python,
  [string]$ScriptEnsaio,
  [int]$Tentativas = 4,
  [int]$EsperaSegundos = 10,
  [double]$MaxHorasOrigem = 30,
  [double]$MaxHorasCopia = 26,
  [double]$PularSeConcluidaHaMenosDe = 0,
  [int]$ManterDias = 30,
  [int]$ManterMinimo = 14,
  [string]$Ssh = "ssh.exe",
  [string]$Scp = "scp.exe"
)
$ErrorActionPreference = "Stop"
$Destino = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destino)
if (-not $PastaAlerta) { $PastaAlerta = $Destino }
$estado = Join-Path $Destino "estado"
New-Item -ItemType Directory -Force $Destino, $estado, $PastaAlerta | Out-Null
$registro = Join-Path $Destino "copia.log"
$alerta = Join-Path $PastaAlerta "ALERTA-copia.txt"
$concluido = Join-Path $estado "concluido.json"
$andamento = Join-Path $estado "em_andamento.json"
$cultura = [Globalization.CultureInfo]::InvariantCulture

function Get-Agora { (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ", $cultura) }
function Hide-Servidor([string]$m) {
  if ($Servidor) { $m = $m.Replace($Servidor, "<servidor>").Replace(($Servidor -split "@")[-1], "<servidor>") }
  $m
}
function Write-Registro([string]$m) {
  "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $(Hide-Servidor $m)" | Add-Content -Path $registro -Encoding utf8
}
function Write-Json($objeto, [string]$caminho) {
  $objeto | ConvertTo-Json -Depth 4 | Set-Content -Path "$caminho.parcial" -Encoding utf8
  Move-Item -Force "$caminho.parcial" $caminho
}
function Send-Alerta([string[]]$linhas) {
  $texto = @("BACKUP DO PALACIO COM PROBLEMA - $(Get-Agora)") + ($linhas | ForEach-Object { Hide-Servidor $_ }) +
           @("Registro: $registro")
  $texto | Set-Content -Path $alerta -Encoding utf8
  if ($Notificar) {
    try {
      Add-Type -AssemblyName System.Windows.Forms, System.Drawing
      $n = New-Object System.Windows.Forms.NotifyIcon
      $n.Icon = [System.Drawing.SystemIcons]::Warning
      $n.Visible = $true
      $n.ShowBalloonTip(10000, "Backup do Palacio", "Problema na copia externa: $alerta", "Warning")
      Start-Sleep -Seconds 10
      $n.Dispose()
    } catch { Write-Registro "aviso na tela indisponivel" }
  }
}
function Get-Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Get-DataDoNome([string]$nome) {
  if ($nome -notmatch '(\d{8}T\d{6}Z)') { return $null }
  [datetime]::ParseExact($Matches[1], "yyyyMMdd'T'HHmmss'Z'", $cultura,
    [Globalization.DateTimeStyles]"AssumeUniversal, AdjustToUniversal")
}
function Get-HorasDesdeConclusao {
  if (-not (Test-Path $concluido)) { return $null }
  try {
    # o PowerShell 7 converte a data sozinho; o 5.1 devolve texto
    $em = (Get-Content -Raw $concluido | ConvertFrom-Json).em
    if ($em -isnot [datetime]) {
      $em = [datetime]::Parse($em, $cultura, [Globalization.DateTimeStyles]"AdjustToUniversal, AssumeUniversal")
    }
    return ((Get-Date).ToUniversalTime() - $em.ToUniversalTime()).TotalHours
  } catch { return $null }
}

if ($SoVerificar) {
  $h = Get-HorasDesdeConclusao
  if ($null -eq $h -or $h -gt $MaxHorasCopia) {
    $quanto = if ($null -eq $h) { "nunca houve copia completa registrada" } else { "ultima copia completa ha {0:N0} h" -f $h }
    Write-Registro "ALERTA verificacao: $quanto"
    Send-Alerta @($quanto)
    exit 1
  }
  exit 0
}

if (-not $Servidor -or -not $Chave) { throw "-Servidor e -Chave sao obrigatorios para copiar" }

# Uma execução por vez. A trava cai sozinha se o processo morrer.
try { $trava = [IO.File]::Open((Join-Path $estado "trava"), "OpenOrCreate", "ReadWrite", "None") }
catch { Write-Registro "outra copia em andamento; nada a fazer"; exit 0 }

$problemas = New-Object System.Collections.Generic.List[string]
$faltando = New-Object System.Collections.Generic.List[string]
$conferidos = 0
$baixados = 0
try {
  if (Test-Path $andamento) {
    Write-Registro "AVISO execucao anterior foi interrompida antes do fim; retomando"
    Send-Alerta @("a execucao anterior foi interrompida antes do fim; retomando agora")
  } elseif ($PularSeConcluidaHaMenosDe -gt 0) {
    $h = Get-HorasDesdeConclusao
    if ($null -ne $h -and $h -lt $PularSeConcluidaHaMenosDe -and -not (Test-Path $alerta)) { exit 0 }
  }
  Write-Json @{ inicio = Get-Agora; pid = $PID } $andamento
  Write-Registro "inicio"

  $opcoes = @("-i", $Chave, "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=20",
              "-o", "ServerAliveInterval=10", "-o", "ServerAliveCountMax=3")
  $origens = [ordered]@{
    "banco"    = "/opt/palacio-quant-ai/backups"
    "contas"   = "/opt/palacio-quant-ai/backups/contas"
    "pesquisa" = "/var/lib/docker/volumes/deploy_backups/_data"
  }
  $remotos = @{}

  foreach ($tipo in $origens.Keys) {
    $origem = $origens[$tipo]
    $pasta = Join-Path $Destino $tipo
    New-Item -ItemType Directory -Force $pasta | Out-Null
    # sobras de execução morta: nunca contam como backup
    Get-ChildItem -LiteralPath $pasta -File -Filter "*.parcial" | Remove-Item -Force

    $lista = $null
    foreach ($t in 1..$Tentativas) {
      $saida = @(& $Ssh @opcoes $Servidor "cd '$origem' && find . -maxdepth 1 -type f ! -name '*.parcial' -exec sha256sum {} +")
      if ($LASTEXITCODE -eq 0) { $lista = $saida; break }
      if ($t -lt $Tentativas) { Start-Sleep -Seconds $EsperaSegundos }
    }
    if ($null -eq $lista) { $problemas.Add("nao foi possivel listar $tipo no servidor"); continue }

    $nomes = @()
    foreach ($linha in $lista) {
      # nome vindo do servidor é dado não confiável: só caracteres seguros, sem pasta
      if ($linha -notmatch '^([0-9a-fA-F]{64})\s+\*?\./([A-Za-z0-9][A-Za-z0-9._-]*)\s*$') {
        $problemas.Add("linha inesperada na listagem de $tipo (ignorada)"); continue
      }
      $hash = $Matches[1].ToLower(); $arq = $Matches[2]
      $nomes += $arq
      $final = Join-Path $pasta $arq
      if ((Test-Path -LiteralPath $final) -and (Get-Sha $final) -eq $hash) { $conferidos++; continue }
      $parcial = "$final.parcial"
      $ok = $false
      foreach ($t in 1..$Tentativas) {
        if (Test-Path -LiteralPath $parcial) { Remove-Item -LiteralPath $parcial -Force }
        & $Scp @opcoes -q "${Servidor}:$origem/$arq" $parcial
        if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $parcial) -and (Get-Sha $parcial) -eq $hash) {
          Move-Item -LiteralPath $parcial -Destination $final -Force
          $ok = $true; break
        }
        if ($t -lt $Tentativas) { Start-Sleep -Seconds $EsperaSegundos }
      }
      if ($ok) { $conferidos++; $baixados++; Write-Registro "copiado $tipo/$arq" }
      else {
        if (Test-Path -LiteralPath $parcial) { Remove-Item -LiteralPath $parcial -Force }
        $faltando.Add("$tipo/$arq"); Write-Registro "ERRO $tipo/$arq (copia incompleta ou sha256 nao confere)"
      }
    }
    $remotos[$tipo] = $nomes

    # o servidor continua produzindo backups?
    $datas = @($nomes | ForEach-Object { Get-DataDoNome $_ } | Where-Object { $_ } | Sort-Object)
    if (-not $datas.Count) { $problemas.Add("nenhum backup de $tipo no servidor") }
    else {
      $idade = ((Get-Date).ToUniversalTime() - $datas[-1]).TotalHours
      if ($idade -gt $MaxHorasOrigem) { $problemas.Add(("o backup mais novo de {0} no servidor tem {1:N0} h" -f $tipo, $idade)) }
    }
  }

  if ($faltando.Count) { $problemas.Add("faltam $($faltando.Count) arquivo(s): $($faltando -join ', ')") }
  $faltando | Set-Content -Path (Join-Path $estado "faltando.txt") -Encoding utf8

  # teste de restauração (carteiras e pesquisa; o banco exige binários do Postgres 17, ver documento)
  if (-not $problemas.Count -and $Python -and $ScriptEnsaio) {
    $trabalho = Join-Path ([IO.Path]::GetTempPath()) "ensaio-palacio-$PID-$(Get-Random)"
    & $Python $ScriptEnsaio --backups $Destino --trabalho $trabalho --sem-banco | Out-Null
    if ($LASTEXITCODE -ne 0) { $problemas.Add("o teste de restauracao falhou") } else { Write-Registro "restauracao testada: ok" }
  }

  if (-not $problemas.Count) {
    Write-Json @{ em = Get-Agora; arquivos = $conferidos; baixados = $baixados } $concluido
    if (Test-Path $alerta) { Remove-Item -LiteralPath $alerta -Force }
    # limpeza SOMENTE depois de cópia completa: nunca o que o servidor ainda tem, nunca abaixo do mínimo
    $limite = (Get-Date).ToUniversalTime().AddDays(-$ManterDias)
    foreach ($tipo in $origens.Keys) {
      Get-ChildItem -LiteralPath (Join-Path $Destino $tipo) -File |
        Where-Object { Get-DataDoNome $_.Name } |
        Sort-Object { Get-DataDoNome $_.Name } -Descending |
        Select-Object -Skip $ManterMinimo |
        Where-Object { (Get-DataDoNome $_.Name) -lt $limite -and $remotos[$tipo] -notcontains $_.Name } |
        Remove-Item -Force
    }
    Write-Registro "fim: ok ($conferidos conferidos, $baixados baixados)"
  }
} catch {
  $problemas.Add("erro inesperado: $($_.Exception.Message)")
} finally {
  # só há marcador "em andamento" depois de uma morte sem aviso; falha tratada gera alerta próprio
  if ($problemas.Count) {
    Write-Registro "fim: FALHA - $($problemas -join ' | ')"
    Send-Alerta $problemas.ToArray()
  }
  if (Test-Path $andamento) { Remove-Item -LiteralPath $andamento -Force }
  $trava.Close()
}
if ($problemas.Count) { exit 1 }
exit 0
