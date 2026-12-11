# Instalador do Modelo Altar (Windows). O Claude roda isto na PRIMEIRA vez num PC (ver "Primeira vez neste PC" no SKILL.md):
#   1) powershell -ExecutionPolicy Bypass -File scripts\instalar.ps1            -> só CONFERE e lista o que falta
#   2) mostra a lista para a pessoa e PEDE PERMISSÃO
#   3) powershell -ExecutionPolicy Bypass -File scripts\instalar.ps1 -Instalar  -> instala o que falta (winget) e prepara a transcrição
param([switch]$Instalar)
$ErrorActionPreference = "Continue"
$falta = @(); $ok = @(); $avisos = @()
function Tem($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
$skill = Split-Path -Parent $PSScriptRoot
$trans = Join-Path $skill "transcricao"

$progs = @(
  @{ nome = "ffmpeg (cortar, juntar e medir vídeo e áudio)"; cmd = "ffmpeg"; id = "Gyan.FFmpeg" },
  @{ nome = "Node.js (roda o motor de render)";              cmd = "node";   id = "OpenJS.NodeJS.LTS" },
  @{ nome = "uv (roda os scripts em Python)";                 cmd = "uv";     id = "astral-sh.uv" }
)
foreach ($p in $progs) { if (Tem $p.cmd) { $ok += $p.nome } else { $falta += $p } }
$chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($chrome) { $ok += "Google Chrome ($chrome)" } else { $falta += @{ nome = "Google Chrome (o render tira uma foto de cada quadro nele)"; cmd = ""; id = "Google.Chrome" } }
if (Tem "node") { $v = (node -v) -replace "v", ""; if ([int]($v.Split(".")[0]) -lt 20) { $avisos += "Node.js $v é velho: precisa do 20 ou mais novo (winget upgrade OpenJS.NodeJS.LTS)." } }

if (-not (Test-Path (Join-Path $skill "motor-render\render.mjs"))) { $avisos += "Falta o motor de render em $skill\motor-render (baixe a skill de novo)." }
$envf = Join-Path $trans ".env"
if (-not ((Test-Path $envf) -and (Select-String -Path $envf -Pattern "ELEVENLABS_API_KEY=\S" -Quiet)) -and -not $env:ELEVENLABS_API_KEY) {
  $avisos += "Sem chave da ElevenLabs. Duas opções: (a) criar uma em elevenlabs.io e gravar em $envf assim: ELEVENLABS_API_KEY=sua_chave, ou (b) usar o Whisper local e grátis (o Claude pergunta na hora de transcrever)."
}

Write-Output "`n=== JÁ TEM ==="; $ok | ForEach-Object { Write-Output "  OK  $_" }
Write-Output "`n=== FALTA INSTALAR ==="; if ($falta.Count) { $falta | ForEach-Object { Write-Output "  --  $($_.nome)   [winget: $($_.id)]" } } else { Write-Output "  nada" }
Write-Output "`n=== AVISOS ==="; if ($avisos.Count) { $avisos | ForEach-Object { Write-Output "  !!  $_" } } else { Write-Output "  nenhum" }

if (-not $Instalar) { Write-Output "`nSó conferi. Para instalar o que falta, rode de novo com -Instalar (peça permissão antes)."; exit 0 }

if ($falta.Count -and -not (Tem "winget")) { Write-Output "`nO winget (instalador do Windows) não existe neste PC. Instale o 'App Installer' pela Microsoft Store e rode de novo."; exit 1 }
foreach ($p in $falta) {
  Write-Output "`nInstalando: $($p.nome)"
  winget install --id $p.id -e --accept-source-agreements --accept-package-agreements --silent
}
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
if ((Tem "uv") -and (Test-Path (Join-Path $trans "pyproject.toml"))) {
  Write-Output "`nPreparando a transcrição e os scripts (uv sync)..."; Push-Location $trans; uv sync; Pop-Location
}
Write-Output "`nPronto. Feche e abra o Claude Code para os programas novos valerem, e rode de novo sem -Instalar para conferir."
