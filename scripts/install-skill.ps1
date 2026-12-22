# install-skill.ps1 — 把仓库内的 easyeda-cli skill 复制到目标框架的技能目录
# 用法:
#   .\scripts\install-skill.ps1 -Target claude
#   .\scripts\install-skill.ps1 -Target claude -Dir "C:\custom\.claude\skills"
param(
  [ValidateSet('claude')]
  [string]$Target = 'claude',
  [string]$Dir
)
$ErrorActionPreference = 'Stop'
$src = Join-Path $PSScriptRoot '..\skills\easyeda-cli' | Resolve-Path
if (-not $Dir) {
  $Dir = if ($Target -eq 'claude') { Join-Path $HOME '.claude\skills' } else { Join-Path $HOME '.claude\skills' }
}
New-Item -ItemType Directory -Path $Dir -Force | Out-Null
$dst = Join-Path $Dir 'easyeda-cli'
if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
Write-Host "installed: $dst"
