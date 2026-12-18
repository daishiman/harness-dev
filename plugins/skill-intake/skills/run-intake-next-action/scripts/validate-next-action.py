#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: validate-next-action
# purpose: 引き渡しモードと関連項目の整合性を検査する
# inputs: next-action.json と同梱の出力スキーマ
# outputs: 検査結果と終了コード
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""next-action.json の最終形を検査する (workflow-manifest.json P4-emit の exitHook)。

decide-mode.py の出力に、呼び出し側 LLM が後処理 (分割案の列挙・D→E の格下げ・
追認結果の記録) を加えた後の形を見る。

検査:
  1. schemas/output.schema.json (additionalProperties:false、mode と handoff_target の対応)
  2. harness_creator_handoff_phase が references/mode-catalog.md の表の、その mode の行と一致
  3. mode=D なら split_candidates が 1 件以上 (空のままなら mode=E へ格下げする)

usage: validate-next-action.py <next-action.json>
exit: 0=PASS / 1=違反 (stderr に FAIL: を全項目) / 2=引数・ファイル・JSON の誤り、同梱スキーマの不備
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCHEMA_PATH = SKILL_DIR / "schemas" / "output.schema.json"
CATALOG_PATH = SKILL_DIR / "references" / "mode-catalog.md"
sys.path.insert(0, str(SKILL_DIR.parents[1] / "scripts"))
import _jsonschema_compat as jsonschema  # noqa: E402

USAGE = "usage: validate-next-action.py <next-action.json>"
# | A | 完全新規 | harness-creator | Step 1 (elicit) |
ROW_RE = re.compile(r"^\|\s*([A-EP])\s*\|[^|]*\|[^|]*\|\s*(.+?)\s*\|\s*$")


def catalog_phases(path: Path = CATALOG_PATH) -> dict:
    """mode-catalog.md の表から {mode: 渡し先 phase} を読む。"""
    phases = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = ROW_RE.match(line)
        if m:
            phases[m.group(1)] = m.group(2)
    return phases


def violations(data) -> list:
    schema = jsonschema.read_schema(SCHEMA_PATH)
    validator = jsonschema.validators.validator_for(schema)(schema)
    errors = [
        f"{'.'.join(str(p) for p in err.absolute_path) or '<root>'}: {err}"
        for err in validator.iter_errors(data, schema_path=SCHEMA_PATH)
    ]
    if errors:  # 形が崩れているときは、後の照合をしない
        return errors
    mode = data["mode"]
    expected = catalog_phases().get(mode)
    if data["harness_creator_handoff_phase"] != expected:
        errors.append(
            f"harness_creator_handoff_phase: {data['harness_creator_handoff_phase']!r} が "
            f"mode-catalog.md の mode {mode} の行 {expected!r} と違う"
        )
    if mode == "D" and not data.get("split_candidates"):
        errors.append("split_candidates: mode=D なのに空 (分割案を列挙するか、mode=E へ格下げする)")
    return errors


@jsonschema.schema_error_exit("validate-next-action")
def main(argv) -> int:
    if len(argv) != 2:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {argv[1]}: {exc}", file=sys.stderr)
        return 2
    errors = violations(data)
    for err in errors:
        print(f"FAIL: {err}", file=sys.stderr)
    if errors:
        return 1
    print(f"PASS: {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
