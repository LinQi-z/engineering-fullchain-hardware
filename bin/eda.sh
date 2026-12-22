#!/usr/bin/env bash
# eda.sh — 定位嘉立创EDA专业版 CLI 并转发参数
# 用法: ./bin/eda.sh --help
# 可用环境变量 EDA_CLI_EXE 指定可执行文件。
set -euo pipefail

exe="${EDA_CLI_EXE:-}"
if [ -z "$exe" ]; then
  for c in lceda-pro easyeda-pro; do
    if command -v "$c" >/dev/null 2>&1; then
      exe="$(command -v "$c")"
      break
    fi
  done
fi

if [ -z "$exe" ]; then
  echo "未找到嘉立创EDA专业版 CLI（lceda-pro / easyeda-pro）。请安装 v4.1.70+，或设置 EDA_CLI_EXE。" >&2
  exit 1
fi

exec "$exe" "$@"
