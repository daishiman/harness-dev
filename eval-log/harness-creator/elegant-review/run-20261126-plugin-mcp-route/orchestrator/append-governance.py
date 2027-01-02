#!/usr/bin/env python3
"""governance-log.jsonl に 1 行だけ追記する (orchestrator 専用。既存の行は書き換えない)。

使い方:
  python3 -I append-governance.py <repo> <entry.json> <targets.json> [--out <candidate.jsonl>] [--write]

- entry.json: 行の欄 (proposal_id・category・status・proposer・approver・authorization_basis・rationale・
  rollback_plan・incident_fix・impact_report・rubric_hash・template_hash・grace_period など)。
  target_path・target_sha256・timestamp はこの script が埋める (entry.json に書かない)。
- targets.json: repo 相対の path の list。sha256 は今のファイルから計算する。
- --out: 追記した後の log の写しを別の場所に書く (validator で先に確かめるため)。
- --write: 本物の log に追記し、新しい log が古い log の bytes で始まることを確かめる (append-only)。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

LOG = ".claude/changelog/governance-log.jsonl"
FILLED = ("target_path", "target_sha256", "timestamp")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("entry")
    ap.add_argument("targets")
    ap.add_argument("--out")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    log_path = os.path.join(a.repo, LOG)
    with open(log_path, "rb") as fh:
        old = fh.read()
    if not old.endswith(b"\n"):
        sys.exit("ERROR: log が改行で終わっていない (追記すると前の行とつながる)")
    rows = [json.loads(line) for line in old.decode("utf-8").splitlines() if line.strip()]

    with open(a.entry, encoding="utf-8") as fh:
        entry = json.load(fh)
    for k in FILLED:
        if k in entry:
            sys.exit(f"ERROR: entry.json に {k} を書かない (script が埋める)")
    pid = entry.get("proposal_id")
    if not pid:
        sys.exit("ERROR: proposal_id が無い")
    if any(r.get("proposal_id") == pid for r in rows):
        sys.exit(f"ERROR: proposal_id が既にある: {pid}")

    with open(a.targets, encoding="utf-8") as fh:
        targets = json.load(fh)
    if len(targets) != len(set(targets)):
        sys.exit("ERROR: targets に重複がある")
    shas = {}
    for t in targets:
        p = os.path.join(a.repo, t)
        if not os.path.isfile(p):
            sys.exit(f"ERROR: target が無い: {t}")
        shas[t] = sha256(p)

    row = {"proposal_id": pid,
           "timestamp": datetime.now(timezone.utc).isoformat(),
           **{k: v for k, v in entry.items() if k != "proposal_id"},
           "target_path": targets,
           "target_sha256": shas}
    line = (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8")
    new = old + line
    print(f"行 {len(rows) + 1}: {pid} / target {len(targets)} 件 / {len(line)} bytes")

    if a.out:
        with open(a.out, "wb") as fh:
            fh.write(new)
        print(f"写し: {a.out}")
    if not a.write:
        print("(--write なしなので本物の log には書かない)")
        return
    with open(log_path, "ab") as fh:
        fh.write(line)
    with open(log_path, "rb") as fh:
        after = fh.read()
    if not after.startswith(old) or after != new:
        sys.exit("ERROR: 追記の後の log が想定と違う (append-only が崩れた)")
    print("追記した (古い log の bytes は変わっていない)")


if __name__ == "__main__":
    main()
