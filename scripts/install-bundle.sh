#!/usr/bin/env bash
# install-bundle.sh — 名前付き bundle の導入と repo-owned 設定の同期。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUNDLE="${1:-}"
if [[ -z "$BUNDLE" ]]; then
  echo "Usage: PLATFORMS=<製品のカンマ区切り> $0 <bundle-name> [導入オプション] (既定: installed、--check は導入状態と設定の照合のみ)" >&2
  echo "利用できる bundle:" >&2
  python3 -c '
import json, sys
with open(sys.argv[1], encoding="utf-8") as source:
    for bundle in json.load(source)["bundles"]:
        print("  - {name}: {description}".format(**bundle))
' "$ROOT/.claude-plugin/bundles.json" >&2
  exit 2
fi
shift

CHECK_ONLY=false
for arg in "$@"; do
  if [[ "$arg" == --check ]]; then
    CHECK_ONLY=true
    break
  fi
done

python3 "$ROOT/plugins/harness-creator/scripts/install-local-plugins.py" \
  --repo-root "$ROOT" --bundle "$BUNDLE" --platform "${PLATFORMS:-installed}" "$@"

SYNC_SCRIPT="$ROOT/plugins/harness-creator/scripts/sync-native-surfaces.py"
if [[ ! -f "$SYNC_SCRIPT" ]]; then
  echo "リポジトリ設定の同期スクリプトが見つかりません: $SYNC_SCRIPT" >&2
  exit 6
fi

if [[ "$CHECK_ONLY" == false ]]; then
  echo "→ リポジトリ所有の Claude/Codex/.agents 設定を同期"
  python3 "$SYNC_SCRIPT" --repo-root "$ROOT" --apply
fi
echo "→ リポジトリ所有の Claude/Codex/.agents 設定を照合"
python3 "$SYNC_SCRIPT" --repo-root "$ROOT" --check
if [[ "$CHECK_ONLY" == true ]]; then
  echo "bundle の導入状態と設定の照合が完了しました。"
else
  echo "bundle の導入と設定の照合が完了しました。フックの信頼は利用者が判断します。"
fi
