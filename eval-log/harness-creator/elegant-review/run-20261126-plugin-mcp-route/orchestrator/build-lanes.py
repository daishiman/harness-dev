#!/usr/bin/env python3
"""再検証の 3 lane に渡す入力 (lane-{logical,meta,system}.json) を作る (orchestrator 専用)。

使い方:
  python3 -I build-lanes.py <repo> <run_dir> <out_dir> --iter N

中身: lane の名前・agent・担当の思考法 (thought-methods.yaml の id・name・template・detects)・
前の反復の指摘のうち、その lane の思考法に付いていたもの (判定を返す対象)・新しい指摘の id の範囲。
"""
from __future__ import annotations

import argparse
import json
import os

import yaml

LANES = {
    "logical": ("logical_structural", "elegant-logical-structural-analyst", range(1, 10), 0),
    "meta": ("meta_divergent", "elegant-meta-divergent-analyst", range(10, 19), 3),
    "system": ("system_strategic", "elegant-system-strategic-analyst", range(19, 31), 6),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("run_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--iter", type=int, required=True)
    a = ap.parse_args()
    tm_path = os.path.join(a.repo, "plugins/harness-creator/skills/run-elegant-review/references/thought-methods.yaml")
    with open(tm_path, encoding="utf-8") as fh:
        tm = yaml.safe_load(fh)
    with open(os.path.join(a.run_dir, "findings.json"), encoding="utf-8") as fh:
        findings = json.load(fh)
    by_pid = {pf["paradigm_id"]: pf for pf in findings["paradigm_findings"]}
    os.makedirs(a.out_dir, exist_ok=True)
    total = 0
    for lane, (key, agent, ids, digit) in LANES.items():
        methods = tm[key]["methods"]
        if len(methods) != len(ids):
            raise SystemExit(f"{lane}: thought-methods の数 {len(methods)} と担当 {len(ids)} が合わない")
        paradigms = []
        for pid, m in zip(ids, methods):
            pf = by_pid[pid]
            if pf["paradigm_name"] != m["id"]:
                raise SystemExit(f"p{pid}: findings の {pf['paradigm_name']} と thought-methods の {m['id']} が合わない")
            paradigms.append({"paradigm_id": pid, "paradigm_name": m["id"], "label": m["name"],
                              "category": pf["category"], "template": m["template"], "detects": m["detects"]})
        prior = [{"paradigm_id": pid, **iss} for pid in ids for iss in by_pid[pid]["issues"]]
        total += len(prior)
        start = a.iter * 1000 - 1000 + digit * 100 + 1  # 反復 3 → F-2001・F-2301・F-2601
        out = {"lane": lane, "agent": agent, "iteration": a.iter, "paradigms": paradigms,
               "prior_issues": prior, "new_issue_id_from": f"F-{start:04d}",
               "new_issue_id_to": f"F-{start + 98:04d}"}
        with open(os.path.join(a.out_dir, f"lane-{lane}.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(f"{lane}: 思考法 {len(paradigms)} / 前の指摘 {len(prior)} / 新しい id {out['new_issue_id_from']}〜")
    print(f"前の指摘の合計 {total}")


if __name__ == "__main__":
    main()
