# Roda o agy numa conta do Maestri, numa pasta isolada. Uso: agy_conta.ps1 <GUID da conta> <pasta> <prompt>
param([string]$Conta, [string]$Pasta, [string]$Prompt)
$env:MAESTRI_REAL_USERPROFILE = 'C:\Users\User'
$env:USERPROFILE = "C:\Users\User\.maestri-local\accounts\$Conta"
$env:HOMEDRIVE = 'C:'
$env:HOMEPATH = "\Users\User\.maestri-local\accounts\$Conta"
$env:SSH_CONNECTION = '127.0.0.1 0 127.0.0.1 0'
$env:JETSKI_OAUTH_TOKEN = ''; $env:AGY_ADC_AUTH = ''; $env:GEMINI_API_KEY = ''
Set-Location $Pasta
agy -p $Prompt --model gemini-4-hydrogen-low --dangerously-skip-permissions --print-timeout 3000s 2>&1 | Select-Object -Last 8
Get-ChildItem | Select-Object Name, Length
