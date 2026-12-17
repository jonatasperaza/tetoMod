# Desinstalador do mod Teto: apaga só os 3 arquivos zTeto_P.* da pasta ~mods (e a pasta, se ficar vazia).
param([string]$GameDir = "")

$ErrorActionPreference = "Stop"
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
        if (Test-Path $g) { return $g }
    }
    return $null
}

if (-not $GameDir) { $GameDir = Find-Game }
if (-not $GameDir) {
    Write-Host 'Não achei o jogo. Rode: desinstalar.bat "caminho\da\pasta\do\jogo" / Game not found: pass the game folder'
    exit 1
}
$mods = Join-Path $GameDir "PUKEY_GODDESS_SHOT_TRICK\Content\Paks\~mods"
$files = @(Get-ChildItem $mods -Filter "zTeto_P.*" -ErrorAction SilentlyContinue)
if ($files.Count -eq 0) {
    Write-Host "O mod não está instalado em $mods / Mod is not installed"
    exit 0
}
$files | ForEach-Object { Write-Host "apagando $($_.Name)"; Remove-Item $_.FullName -Force }
if (-not (Get-ChildItem $mods -Force)) { Remove-Item $mods -Force }
Write-Host "Mod removido. O jogo volta ao original. / Mod removed." -ForegroundColor Green
