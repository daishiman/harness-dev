#!/usr/bin/env bash
# check-scripts-drift.sh — Phase 2 後の script 参照整合を検証する。
#
# root scripts/ の symlink (plugin の script を指す) が解決できることを gate にする。
# 写し (実体コピー) の byte 一致は scripts/lint-vendored-ssot.py が見る。
#
# Usage:
#   bash scripts/check-scripts-drift.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BROKEN="$(find "$ROOT/scripts" -type l ! -exec test -e {} \; -print)"
if [[ -n "$BROKEN" ]]; then
  echo "$BROKEN" >&2
  exit 1
fi
