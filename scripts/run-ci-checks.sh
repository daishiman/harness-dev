#!/usr/bin/env bash
# CI と同等の機械チェックをローカルで一括実行する。
# pre-push hook / 手動実行 (bash scripts/run-ci-checks.sh) の双方から呼ばれる。
# 内容の良し悪し (LLM 自由度領域) は判定対象外。構造・命名・SSOT・symlink drift のみ。
#
# CI の段の正本は .github/workflows/*.yml。本 script は段を手で写さず、
# scripts/extract-ci-workflow-steps.py が pull_request で起動する workflow から書き出した段を
# そのまま実行する。手写しの一覧は workflow とずれる (PR #83: validate-plugin-packages.py の
# PKG-007 をローカルが持たず、push 後の CI で初めて落ちた)。
#
# 環境変数:
#   CI_CHECKS_SKIP_JOBS="plugin-tests"  指定した job id の段を飛ばす (空白区切り)。飛ばした段は
#                                       サマリの Skipped に出る。CI と同じ範囲ではなくなるので、
#                                       push 前の最終確認では使わない。
#   STRICT_ALL_PLUGINS=1                continue-on-error: true の CI 段 (mode=soft) の失敗も error にする。
#
# 失敗したチェックを蓄積して全て表示するため、最初の失敗で抜けず continue する。
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

FAILED=()
PASSED=()
WARNED=()
SKIPPED=()

# continue-on-error: true の CI 段は、CI と同じく失敗しても warning にとどめる。STRICT_ALL_PLUGINS=1 で error にする。
STRICT_ALL_PLUGINS="${STRICT_ALL_PLUGINS:-0}"

run() {
  local label="$1"; shift
  if "$@"; then
    PASSED+=("$label")
  else
    FAILED+=("$label")
  fi
}

# mode=soft の段: 失敗しても STRICT_ALL_PLUGINS=1 でない限り warning 扱い
run_soft() {
  local label="$1"; shift
  if "$@"; then
    PASSED+=("$label")
  elif [ "$STRICT_ALL_PLUGINS" = "1" ]; then
    FAILED+=("$label")
  else
    echo "[WARN] $label failed (continue-on-error の段: STRICT_ALL_PLUGINS=1 で error 化)" >&2
    WARNED+=("$label")
  fi
}

# ── CI workflow の段 (正本: pull_request で起動する .github/workflows/*.yml) ──
# if 条件や GitHub 式 (${{ }}) に依存する段はローカルで評価できないので、理由付きで
# Skipped に出す (黙って捨てない)。pip install の行は環境を書き換えないよう除く。
STEP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/run-ci-checks.XXXXXX")"
trap 'rm -rf "$STEP_DIR"' EXIT

# GitHub の runner が段に渡す RUNNER_TEMP と GITHUB_ENV を、ローカルでも同じ約束で用意する。
# workflow には `echo "KEY=VALUE" >> "$GITHUB_ENV"` で後ろの段へ環境変数を渡す段がある
# (例: PYTHONPYCACHEPREFIX を $RUNNER_TEMP へ向ける段)。これが無いと、その段が手元だけで落ち、
# 後ろの段は bytecode をツリーへ書いて偽の失敗を出す (PR #85)。GITHUB_ENV は job ごとに分け、
# 書いた値は同じ job の後ろの段にだけ効かせる (GitHub と同じ)。複数行の値 (KEY<<EOF) は扱わない。
# GitHub との違い: GITHUB_PATH (PATH への追加) と GITHUB_OUTPUT (段の出力) は用意しないので、
# それに書く段は手元では効かない。RUNNER_TEMP は job ごとに分けず、全 job で1つのディレクトリを使う
# (GitHub では job ごとに新しい runner になる)。job をまたいで RUNNER_TEMP のファイルを当てにする段は
# 手元だけ通りうる。pull_request で起動する workflow の段は、いま GITHUB_PATH・GITHUB_OUTPUT に書かず、
# RUNNER_TEMP も PYTHONPYCACHEPREFIX の置き場にしか使わない。
export RUNNER_TEMP="$STEP_DIR/runner-temp"
mkdir -p "$RUNNER_TEMP" "$STEP_DIR/github-env"

run_step() {
  local env_file="$1" step="$2"
  (
    while IFS= read -r line || [ -n "$line" ]; do
      case "$line" in *=*) ;; *) continue ;; esac
      name="${line%%=*}"
      case "$name" in ''|[0-9]*|*[!A-Za-z0-9_]*) continue ;; esac
      export "$name=${line#*=}"
    done < "$env_file"
    export GITHUB_ENV="$env_file"
    bash "$step"
  )
}

if python3 scripts/extract-ci-workflow-steps.py --out-dir "$STEP_DIR" --skip-jobs "${CI_CHECKS_SKIP_JOBS:-}"; then
  for step in "$STEP_DIR"/*.sh; do
    [ -f "$step" ] || continue
    label="$(sed -n '1s/^# label: //p' "$step")"
    mode="$(sed -n '2s/^# mode: //p' "$step")"
    # label は "<workflow>:<job>: <段の名前>"。job ごとの GITHUB_ENV のファイル名にする。
    job_env="$STEP_DIR/github-env/$(printf '%s' "${label%%: *}" | tr -c 'A-Za-z0-9._-' '_').env"
    : >> "$job_env"
    echo "## $label"
    if [ "$mode" = "soft" ]; then
      run_soft "$label" run_step "$job_env" "$step"
    else
      run "$label" run_step "$job_env" "$step"
    fi
  done
  while IFS="$(printf '\t')" read -r label reason; do
    [ -n "$label" ] && SKIPPED+=("$label: $reason")
  done < "$STEP_DIR/skipped.tsv"
else
  FAILED+=("extract-ci-workflow-steps (CI の段を書き出せない)")
fi

# ローカルだけの追加検査は置かない。CI の段と同じものだけを走らせ、手元と CI の合否をずらさない
# (skill の tree / completeness / frontmatter は governance-check の全 plugin 巡回、被覆率の ratchet と
# native surface の検査は harness-creator-kit-ci の段として上で走る)。

# ── サマリ ──
echo
echo "========================================"
echo "PASS: ${#PASSED[@]} / WARN: ${#WARNED[@]} / SKIP: ${#SKIPPED[@]} / FAIL: ${#FAILED[@]}"
echo "========================================"
if (( ${#WARNED[@]} > 0 )); then
  echo "Warned checks (continue-on-error の段、STRICT_ALL_PLUGINS=1 で error 化):"
  for w in "${WARNED[@]}"; do echo "  - $w"; done
fi
if (( ${#SKIPPED[@]} > 0 )); then
  echo "Skipped CI steps (ローカルで評価できない、または CI_CHECKS_SKIP_JOBS で除外):"
  for s in "${SKIPPED[@]}"; do echo "  - $s"; done
fi
if (( ${#FAILED[@]} > 0 )); then
  echo "Failed checks:"
  for f in "${FAILED[@]}"; do echo "  - $f"; done
  exit 1
fi
echo "All CI-equivalent checks passed."
exit 0
