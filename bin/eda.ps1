# eda.ps1 — 定位嘉立创EDA专业版 CLI 并转发参数
# 用法: .\bin\eda.ps1 --help
# 可用环境变量 EDA_CLI_EXE 指定可执行文件。
$ErrorActionPreference = 'Stop'

$candidates = @()
if ($env:EDA_CLI_EXE) { $candidates += $env:EDA_CLI_EXE }
$candidates += @(
  'lceda-pro',
  'easyeda-pro',
  (Join-Path $env:LOCALAPPDATA 'Programs\lceda-pro\lceda-pro.exe'),
  (Join-Path $env:LOCALAPPDATA 'Programs\easyeda-pro\easyeda-pro.exe'),
  'C:\Program Files\lceda-pro\lceda-pro.exe',
  'C:\Program Files\easyeda-pro\easyeda-pro.exe'
)

$exe = $null
foreach ($c in $candidates) {
  if (-not $c) { continue }
  $cmd = Get-Command $c -ErrorAction SilentlyContinue
  if ($cmd) { $exe = $cmd.Source; break }
  if (Test-Path -LiteralPath $c) { $exe = $c; break }
}

if (-not $exe) {
  Write-Error '未找到嘉立创EDA专业版 CLI（lceda-pro / easyeda-pro）。请安装 v4.1.70+，或设置 EDA_CLI_EXE 指向可执行文件。'
  exit 1
}

& $exe @args
exit $LASTEXITCODE
