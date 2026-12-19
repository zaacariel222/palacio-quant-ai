# Cópia externa dos backups do VPS para este computador (Fase 07). Sem serviço contratado.
# Uso: powershell -File infra\puxar_backups.ps1 -Servidor root@SEU_IP -Chave $HOME\.ssh\palacio_vps -Destino D:\PalacioBackups
# Copia os 3 tipos de backup (PostgreSQL, carteiras por conta, pesquisa), confere o sha256 de cada arquivo
# (calculado no servidor ANTES da cópia) e registra o resultado em Destino\conferencia.jsonl. Nada é apagado no servidor.
param(
  [Parameter(Mandatory = $true)][string]$Servidor,
  [Parameter(Mandatory = $true)][string]$Chave,
  [Parameter(Mandatory = $true)][string]$Destino
)
$ErrorActionPreference = "Stop"
$ssh = @("-i", $Chave, "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes")
$quando = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$pasta = Join-Path $Destino $quando
New-Item -ItemType Directory -Force $pasta | Out-Null

# 1) No servidor: junta os backups mais recentes numa pasta temporária e calcula os hashes.
$remoto = @'
set -e
cd /opt/palacio-quant-ai
T=$(mktemp -d /root/exportar-XXXX)
cp "$(ls -t backups/palacio-*.dump | head -1)" "$T/"
ls -t backups/contas/contas-*.tar.gz 2>/dev/null | head -1 | xargs -r -I{} cp {} "$T/"
docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml exec -T backup sh -c 'ls -t /dados/backups/*.tar.gz | head -1' | xargs -I{} docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml cp backup:{} "$T/"
cd "$T" && sha256sum * > SHA256SUMS && echo "$T"
'@
# Em checkout Windows este arquivo é CRLF; o bash do servidor não aceita o retorno de carro.
$remoto = $remoto -replace "`r", ""
$tmp = (& ssh @ssh $Servidor $remoto | Select-Object -Last 1).Trim()
if (-not $tmp.StartsWith("/root/exportar-")) { throw "pasta temporária inesperada: $tmp" }

# 2) Copia e confere.
& scp @ssh -q "${Servidor}:$tmp/*" $pasta
& ssh @ssh $Servidor "rm -rf '$tmp'"
$ok = $true
foreach ($linha in Get-Content (Join-Path $pasta "SHA256SUMS")) {
  $esperado, $nome = $linha -split "\s+\*?", 2
  $real = (Get-FileHash (Join-Path $pasta $nome) -Algorithm SHA256).Hash.ToLower()
  $confere = $real -eq $esperado
  if (-not $confere) { $ok = $false }
  @{ em = $quando; arquivo = $nome; sha256 = $real; confere = $confere } | ConvertTo-Json -Compress | Add-Content (Join-Path $Destino "conferencia.jsonl")
}
if (-not $ok) { throw "algum arquivo não confere com o hash do servidor: ver conferencia.jsonl" }
Write-Output "cópia externa conferida em $pasta"
