# Instalador do mod Teto para PUKEY GODDESS SHOT TRICK (não oficial).
# Monta o trio zTeto_P a partir da SUA cópia do jogo: o pacote não traz nenhum arquivo do jogo.
# Não altera nenhum arquivo do jogo: só cria a pasta Content\Paks\~mods com 3 arquivos zTeto_P.*
param([string]$GameDir = "", [string]$OutDir = "", [switch]$PrintInstalled)   # OutDir: só para teste (grava fora do jogo)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$retoc = Join-Path $PSScriptRoot "retoc.exe"
$data = Join-Path $root "data"
$cfg = Get-Content (Join-Path $data "patches.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$name = $cfg.name

function Find-Game {
    $steam = (Get-ItemProperty "HKCU:\Software\Valve\Steam" -ErrorAction SilentlyContinue).SteamPath
    $libs = @()
    if ($steam) {
        $libs += ($steam -replace "/", "\")
        $vdf = Join-Path $steam "steamapps\libraryfolders.vdf"
        if (Test-Path $vdf) {
            foreach ($m in [regex]::Matches((Get-Content $vdf -Raw), '"path"\s+"([^"]+)"')) {
                $libs += ($m.Groups[1].Value -replace "\\\\", "\")
            }
        }
    }
    foreach ($l in ($libs | Select-Object -Unique)) {
        $g = Join-Path $l "steamapps\common\PUKEY_GODDESS_SHOT_TRICK"
        if (Test-Path (Join-Path $g "PUKEY_GODDESS_SHOT_TRICK\Content\Paks")) { return $g }
    }
    return $null
}

function Invoke-Retoc([string[]]$a) {
    $out = & $retoc @a 2>&1
    if ($LASTEXITCODE -ne 0) { $out | Select-Object -Last 15 | Write-Host; throw "retoc falhou: $($a[0])" }
}

Write-Host "== Mod Teto: instalação / install" -ForegroundColor Cyan
if (-not $GameDir) { $GameDir = Find-Game }
if (-not $GameDir -or -not (Test-Path $GameDir)) {
    Write-Host "Não achei o jogo na Steam. Rode assim, com o caminho da pasta do jogo: / Game not found in Steam. Run it with the game folder:"
    Write-Host '  instalar.bat "D:\SteamLibrary\steamapps\common\PUKEY_GODDESS_SHOT_TRICK"'
    exit 1
}
$paks = Join-Path $GameDir "PUKEY_GODDESS_SHOT_TRICK\Content\Paks"
$mods = if ($OutDir) { $OutDir } else { Join-Path $paks "~mods" }
$marker = Join-Path $mods "$name.version.txt"
if ($PrintInstalled) {
    if ((Test-Path $marker) -and (Test-Path (Join-Path $mods "$name.utoc"))) { (Get-Content $marker -Raw).Trim() } else { "0" }
    exit 0
}
Write-Host "Jogo: $GameDir"
if (-not $OutDir -and (Get-Process -Name "PUKEY_GODDESS_SHOT_TRICK*" -ErrorAction SilentlyContinue)) {
    Write-Host "Feche o jogo antes de instalar (ele trava os arquivos do mod). / Close the game first." -ForegroundColor Red
    exit 1
}

$acf = Join-Path (Split-Path (Split-Path $GameDir)) "appmanifest_4150720.acf"
if (Test-Path $acf) {
    $m = [regex]::Match((Get-Content $acf -Raw), '"buildid"\s+"(\d+)"')
    if ($m.Success -and $m.Groups[1].Value -ne $cfg.game_build) {
        Write-Host "Aviso: o jogo está na versão $($m.Groups[1].Value); o mod foi feito na $($cfg.game_build). Vou tentar e conferir byte a byte. / Warning: game build differs from the one the mod was made for; trying anyway." -ForegroundColor Yellow
    }
}

$work = Join-Path $env:TEMP ("tetomod_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Force $work | Out-Null
try {
    $wanted = @($cfg.patches | ForEach-Object { $_.package })
    Write-Host "1/4 lendo $($wanted.Count) assets da sua cópia do jogo... / reading assets from your game"
    $legacy = Join-Path $work "legacy"
    $a = @("to-legacy", "--version", $cfg.retoc_version)
    foreach ($w in $wanted) { $a += @("-f", $w) }
    Invoke-Retoc ($a + @($paks, $legacy))
    Get-ChildItem $legacy -Recurse -File | Where-Object { $wanted -notcontains $_.BaseName } | Remove-Item -Force

    Write-Host "2/4 montando o container $name... / building container"
    New-Item -ItemType Directory -Force (Join-Path $work "tmp") | Out-Null
    Invoke-Retoc @("to-zen", "--version", $cfg.retoc_version, $legacy, (Join-Path $work "tmp\$name.utoc"))
    $raw = Join-Path $work "raw"
    Invoke-Retoc @("unpack-raw", (Join-Path $work "tmp\$name.utoc"), $raw)
    $manifest = Get-Content (Join-Path $raw "manifest.json") -Raw | ConvertFrom-Json
    $present = @($manifest.chunk_paths.PSObject.Properties | ForEach-Object { $_.Name })

    Write-Host "3/4 aplicando $($cfg.patches.Count) trocas (texturas e tabela da boca)... / applying patches"
    $sha = [System.Security.Cryptography.SHA256]::Create()
    foreach ($p in $cfg.patches) {
        if ($present -notcontains $p.cid) { throw "chunk $($p.cid) ($($p.package)) não apareceu no container" }
        $origFile = Join-Path $work ("orig_" + $p.cid)
        Invoke-Retoc @("get", $paks, $p.cid, $origFile)
        $chunk = [System.IO.File]::ReadAllBytes($origFile)
        if ($p.kind -eq "mip") {
            $seg = New-Object byte[] $p.length
            [Array]::Copy($chunk, [int]$p.offset, $seg, 0, [int]$p.length)
            $h = -join ($sha.ComputeHash($seg) | ForEach-Object { $_.ToString("x2") })
            if ($h -ne $p.orig_sha256) { throw "$($p.package): a textura original do seu jogo é diferente da esperada (jogo atualizado?)" }
            $new = [System.IO.File]::ReadAllBytes((Join-Path $data $p.file))
            [Array]::Copy($new, 0, $chunk, [int]$p.offset, $new.Length)
        } else {
            if ($chunk.Length -ne $p.size) { throw "$($p.package): tamanho diferente do esperado (jogo atualizado?)" }
            foreach ($e in $p.edits) {
                $off = [int]$e[0]; $oldHash = $e[1]; $nw = $e[2]; $n = $nw.Length / 2
                $seg = New-Object byte[] $n
                [Array]::Copy($chunk, $off, $seg, 0, $n)
                $h = -join ($sha.ComputeHash($seg) | ForEach-Object { $_.ToString("x2") })
                if ($h -ne $oldHash) { throw "$($p.package): conteúdo diferente do esperado (jogo atualizado?)" }
                for ($i = 0; $i -lt $n; $i++) { $chunk[$off + $i] = [Convert]::ToByte($nw.Substring(2 * $i, 2), 16) }
            }
        }
        [System.IO.File]::WriteAllBytes((Join-Path $raw ("chunks\" + $p.cid)), $chunk)
        Remove-Item $origFile -Force
    }

    Write-Host "4/4 gravando em $mods ... / writing"
    $out = Join-Path $work "out"
    New-Item -ItemType Directory -Force $out | Out-Null
    Invoke-Retoc @("pack-raw", $raw, (Join-Path $out "$name.utoc"))
    New-Item -ItemType Directory -Force $mods | Out-Null
    Copy-Item (Join-Path $out "$name.utoc"), (Join-Path $out "$name.ucas"), (Join-Path $data "$name.pak") $mods -Force
    Set-Content -Path $marker -Value ([string]$cfg.version) -Encoding ASCII
    Write-Host ""
    Write-Host "Pronto! Abra o jogo. Para remover: desinstalar.bat / Done! Start the game. To remove: desinstalar.bat" -ForegroundColor Green
} finally {
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}
