# Installe les 3 outils son sous Windows (PowerShell). Prerequis : Python 3.10+, Git, FFmpeg
#   winget install Python.Python.3.12 ; winget install Git.Git ; winget install Gyan.FFmpeg
$ErrorActionPreference = "Stop"
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "== 1/3 earshot =="
python -m venv "$Dir\.venv"
& "$Dir\.venv\Scripts\python.exe" -m pip install -q --upgrade pip
& "$Dir\.venv\Scripts\pip.exe" install -q "earshot[mcp,listen,images] @ git+https://github.com/Leonxlnx/earshot"
& "$Dir\.venv\Scripts\earshot.exe" make "a fast whoosh" -o "$Dir\test-whoosh.wav"

Write-Host "== 2/3 real-sfx (skill Claude Code) =="
$Tmp = Join-Path $env:TEMP ("clipwing-" + [guid]::NewGuid())
git clone -q --depth 1 https://github.com/Clipwing/skills.git $Tmp
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Remove-Item -Recurse -Force "$HOME\.claude\skills\real-sfx" -ErrorAction SilentlyContinue
Copy-Item -Recurse "$Tmp\skills\real-sfx" "$HOME\.claude\skills\"
Push-Location "$HOME\.claude\skills\real-sfx"
python scripts\setup.py init --uisfx --index
python scripts\setup.py check
Pop-Location

Write-Host "== 3/3 Openverse (API publique, sans cle) =="
(Invoke-RestMethod "https://api.openverse.org/v1/audio/?q=whoosh&license=cc0&page_size=3").results | Select-Object title, license, url

Write-Host ""
Write-Host "MCP earshot pour Claude Code :  claude mcp add earshot -- `"$Dir\.venv\Scripts\earshot.exe`" mcp"
Write-Host "Redemarre Claude Code pour charger le skill real-sfx."
