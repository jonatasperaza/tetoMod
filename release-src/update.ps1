# Atualizador do mod Teto: baixa a versão mais nova do GitHub e instala.
# Só fala com github.com (repositório jonatasperaza/tetoMod). Não mexe em arquivos do jogo:
# quem instala é o install.ps1 da versão nova, igual ao instalar.bat.
param([string]$GameDir = "")

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$root = Split-Path -Parent $PSScriptRoot
$repo = "jonatasperaza/tetoMod"

$local = "0"
$pj = Join-Path $root "data\patches.json"
if (Test-Path $pj) {
    $cfg = Get-Content $pj -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($cfg.version) { $local = [string]$cfg.version }
}
# a versão que vale é a instalada no jogo (marcador gravado pelo install.ps1), não a desta pasta
$inst = Join-Path $PSScriptRoot "install.ps1"
$pa = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $inst, "-PrintInstalled")
if ($GameDir) { $pa += @("-GameDir", $GameDir) }
$folder = $local
$local = (& powershell @pa | Select-Object -Last 1)
if (-not $local) { $local = "0" }
Write-Host "Versão instalada no jogo: $local (pasta: $folder)"

Write-Host "Procurando a versão mais nova..."
$rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/latest" -Headers @{ "User-Agent" = "TetoMod-updater" }
$latest = ($rel.tag_name -replace "^v", "")
Write-Host "Versão mais nova:  $latest"

function Get-Ver($s) { try { [version]($s + $(if ($s -notmatch "\.") { ".0" } else { "" })) } catch { [version]"0.0" } }
if ((Get-Ver $latest) -le (Get-Ver $folder) -and (Get-Ver $folder) -gt (Get-Ver $local)) {
    Write-Host "Esta pasta já tem a versão ${folder}: instalando no jogo... / Installing $folder"
    $a = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $inst)
    if ($GameDir) { $a += @("-GameDir", $GameDir) }
    & powershell @a
    exit $LASTEXITCODE
}
if ((Get-Ver $latest) -le (Get-Ver $local)) {
    Write-Host "Você já está na versão mais nova. Nada a fazer. / Already up to date."
    exit 0
}

$asset = $rel.assets | Where-Object { $_.name -like "TetoMod-*.zip" } | Select-Object -First 1
if (-not $asset) { throw "A versão $latest não tem o zip do mod." }

$tmp = Join-Path $env:TEMP ("TetoMod-update-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force $tmp | Out-Null
try {
    $zip = Join-Path $tmp $asset.name
    Write-Host "Baixando $($asset.name) ($([math]::Round($asset.size / 1MB)) MB)..."
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip -UseBasicParsing
    Expand-Archive -Path $zip -DestinationPath (Join-Path $tmp "x") -Force
    $new = Get-ChildItem (Join-Path $tmp "x") -Directory | Select-Object -First 1
    if (-not $new -or -not (Test-Path (Join-Path $new.FullName "tools\install.ps1"))) { throw "Zip inesperado: não achei tools\install.ps1." }

    # instala com o instalador da versão nova
    $a = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $new.FullName "tools\install.ps1"))
    if ($GameDir) { $a += @("-GameDir", $GameDir) }
    & powershell @a
    if ($LASTEXITCODE -ne 0) { throw "A instalação da versão $latest falhou (código $LASTEXITCODE)." }

    # troca os arquivos desta pasta pelos da versão nova (menos o atualizar.bat, que está rodando agora)
    Get-ChildItem $new.FullName -Recurse -File | ForEach-Object {
        $rel2 = $_.FullName.Substring($new.FullName.Length + 1)
        if ($rel2 -ieq "atualizar.bat") { return }
        $dst = Join-Path $root $rel2
        New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
        Copy-Item $_.FullName $dst -Force
    }
    Write-Host ""
    Write-Host "Atualizado para a versão $latest. Pode abrir o jogo. / Updated to $latest."
}
finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
