# Installs or updates every-skill for Claude Code on Windows.
# usage: powershell -ExecutionPolicy Bypass -File install.ps1 [-Target <skills folder>] [-Uninstall]
param([string]$Target = (Join-Path $HOME '.claude\skills'), [switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$src = Join-Path $PSScriptRoot 'skills\every-skill'
$dst = Join-Path $Target 'every-skill'
if (Test-Path $dst) {
    $entry = Join-Path $dst 'SKILL.md'
    if (-not ((Test-Path $entry) -and (Select-String -Path $entry -Pattern '^name: every-skill$' -Quiet))) {
        throw "$dst exists but is something else. Nothing was changed."
    }
    if ((Get-Item $dst).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "$dst is a link. Nothing was changed." }
    Remove-Item -LiteralPath $dst -Recurse -Force
}
if ($Uninstall) { Write-Host "Removed $dst"; exit 0 }
New-Item -ItemType Directory -Force -Path $Target | Out-Null
robocopy $src $dst /E /MT:16 /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "Copy failed, robocopy code $LASTEXITCODE" }
$n = @(Get-ChildItem (Join-Path $dst 'library') -Directory | Get-ChildItem -Directory).Count
Write-Host "Installed every-skill with $n guides in $dst"
Write-Host 'Start a new Claude Code session and type /every-skill, or just ask for something.'
exit 0
