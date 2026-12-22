#!/usr/bin/env bash
# install-skill.sh — 把仓库内的 easyeda-cli skill 复制到目标框架的技能目录
# 用法: ./scripts/install-skill.sh [claude]
set -euo pipefail
target="${1:-claude}"
root="$(cd "$(dirname "$0")/.." && pwd)"
src="$root/skills/easyeda-cli"
case "$target" in
  claude) dst_dir="${HOME}/.claude/skills" ;;
  *) echo "unsupported target: $target" >&2; exit 1 ;;
esac
mkdir -p "$dst_dir"
rm -rf "$dst_dir/easyeda-cli"
cp -R "$src" "$dst_dir/easyeda-cli"
echo "installed: $dst_dir/easyeda-cli"
