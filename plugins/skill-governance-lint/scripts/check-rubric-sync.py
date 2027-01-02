#!/usr/bin/env python3
# /// script
# name: check-rubric-sync
# purpose: Detect version or hash drift between canonical and evaluator rubrics.
# inputs:
#   - argv: no required arguments
# outputs:
#   - stdout: OK status
#   - stderr: drift findings
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# ///
"""check-rubric-sync.py — upstream rubric と evaluator 派生 rubric の版ずれ検出.

ref-skill-design-rubric/references/rubric.json (upstream 正本) の SHA-256 と rubric_version
を計算し、run-build-skill/references/rubric.json と照合する。

照合戦略:
  1. 両方の `rubric_version` を比較する。
  2. 派生側に `rubric_hash` があれば SHA-256 と `upstream_version_pin` も照合する。
     ハッシュが無い旧派生でも、明示された pin は正本の版と照合する。
  3. 不一致は exit 1 で `RUBRIC_DRIFT:` を stderr に出力する。

stdlib only / Python 3.9+.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

# __file__ = <repo>/plugins/skill-governance-lint/scripts/check-rubric-sync.py
REPO_ROOT = Path(__file__).resolve().parents[3]
UPSTREAM = (
    REPO_ROOT
    / "plugins"
    / "harness-creator"
    / "skills"
    / "ref-skill-design-rubric"
    / "references"
    / "rubric.json"
)
DERIVED = (
    REPO_ROOT
    / "plugins"
    / "harness-creator"
    / "skills"
    / "run-build-skill"
    / "references"
    / "rubric.json"
)


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    for p in (UPSTREAM, DERIVED):
        if not p.exists():
            print(f"RUBRIC_DRIFT: missing file {p}", file=sys.stderr)
            return 1

    upstream_hash = sha256_of(UPSTREAM)
    upstream_doc = load_json(UPSTREAM)
    derived_doc = load_json(DERIVED)

    upstream_version = upstream_doc.get("rubric_version")
    derived_version = derived_doc.get("rubric_version")
    derived_hash_field = derived_doc.get("rubric_hash")
    if not isinstance(upstream_version, str) or not upstream_version or derived_version != upstream_version:
        print(
            "RUBRIC_DRIFT: rubric_version mismatch\n"
            f"  upstream  ({UPSTREAM.relative_to(REPO_ROOT)}): {upstream_version}\n"
            f"  derived   ({DERIVED.relative_to(REPO_ROOT)}): {derived_version}",
            file=sys.stderr,
        )
        return 1
    if derived_hash_field is not None or "upstream_version_pin" in derived_doc:
        pin = derived_doc.get("upstream_version_pin")
        if pin != upstream_version:
            print(
                f"RUBRIC_DRIFT: upstream_version_pin mismatch: upstream={upstream_version} derived={pin}",
                file=sys.stderr,
            )
            return 1

    if derived_hash_field is not None:
        if derived_hash_field != upstream_hash:
            print(
                "RUBRIC_DRIFT: hash mismatch\n"
                f"  upstream  ({UPSTREAM.relative_to(REPO_ROOT)}): {upstream_hash}\n"
                f"  derived   ({DERIVED.relative_to(REPO_ROOT)}) rubric_hash: {derived_hash_field}",
                file=sys.stderr,
            )
            return 1
        print(
            f"OK: rubric_hash matches ({upstream_hash[:12]}…) "
            f"version={upstream_version}"
        )
        return 0

    print(
        f"OK: rubric_version matches ({upstream_version}); "
        f"upstream sha256={upstream_hash[:12]}…  "
        "(consider adding `rubric_hash` to derived for strict checking)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
