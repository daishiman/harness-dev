#!/usr/bin/env python3
"""elegant-review の再検証 3 lane の結果を、1 つの findings.json にまとめる (orchestrator 専用)。

使い方:
  python3 -I merge.py <run_dir> <reeval_dir> --iter N [--write]

- 前の反復の findings: <run_dir>/findings-iter{N-1}.json があればそれ、無ければ <run_dir>/findings.json。
  --write のとき、findings-iter{N-1}.json が無ければ今の findings.json をその名前で残してから上書きする。
- lane の結果: <reeval_dir>/out-{logical,meta,system}.json
  形: {lane, agent, prior_issue_verdicts[], paradigm_findings[], notes}
- orchestrator の指摘 (任意): <reeval_dir>/orchestrator-issues.json  [{paradigm_id, issue}] の list
- 重複の統合 (任意): <reeval_dir>/dedup.json  [{drop, keep}] の list
- 書き出し (--write): findings-phase2-{lane}-iter{N}.json・prior-issue-verdicts-iter{N}.json・findings.json

規則 (run-elegant-review SKILL.md):
- condition_signal と condition の対応: contradiction→C1 / omission→C2 / inconsistency→C3 / dependency_break→C4。
  smell は condition を持たない。
- 前の反復の指摘は、どれも lane からちょうど 1 つの判定 (verdict) を受ける。
  open・partial・needs_human は持ち越し、resolved・obsolete は落とす。
- four_conditions は issues の signal から数え直す。FAIL が 1 つでもあれば run_status は incomplete。
- 各思考法の condition_matrix は、持ち越し・統合を済ませたあとの、その思考法の issues に合わせる
  (validate-paradigm-coverage.py --strict-signal の規則)。build-verdict は指摘を 1 件ずつ数えるので、
  同じ指摘を複数の思考法へ写すと二重に数える。だから指摘を写さず、表のほうを直す。
  レーンの元の判定は evidence の先頭に書き、prior-issue-verdicts-iter{N}.json の matrix_reconciliation に残す。
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone

LANES = {
    "logical": ("elegant-logical-structural-analyst", range(1, 10)),
    "meta": ("elegant-meta-divergent-analyst", range(10, 19)),
    "system": ("elegant-system-strategic-analyst", range(19, 31)),
}
SIG2COND = {"contradiction": "C1", "omission": "C2", "inconsistency": "C3", "dependency_break": "C4"}
SIGNALS = set(SIG2COND) | {"smell"}
BUCKETS = {"dependency-loop", "eval-log", "hook-ci", "rubric-governance", "dogfooding",
           "variable-abstraction", "doc", "schema", "other"}
SEVERITIES = ["low", "medium", "high", "critical"]
CARRY = {"open": "変わっていない", "partial": "一部だけ直った", "needs_human": "利用者の判断が要る"}
VERDICTS = set(CARRY) | {"resolved", "obsolete"}
COND_LABEL = {"C1": "矛盾なし", "C2": "漏れなし", "C3": "整合性あり", "C4": "依存関係整合"}


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def load(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def norm_location(loc):
    if isinstance(loc, dict):
        return loc
    if isinstance(loc, str):
        path, _, line = loc.partition(":")
        out = {"file": path}
        head = line.split("-")[0].split(",")[0]
        if head.isdigit():
            out["line"] = int(head)
        return out
    return {"file": str(loc)}


def norm_issue(issue: dict, where: str) -> dict:
    i = dict(issue)
    for key in ("id", "severity", "bucket", "description", "recommended_intervention", "condition_signal"):
        if not i.get(key):
            die(f"{where}: issue に {key} が無い: {json.dumps(issue, ensure_ascii=False)[:200]}")
    if i["severity"] not in SEVERITIES:
        die(f"{where} {i['id']}: severity が不正: {i['severity']}")
    if i["bucket"] not in BUCKETS:
        i["bucket"] = "other"
    sig = i["condition_signal"]
    if sig not in SIGNALS:
        die(f"{where} {i['id']}: condition_signal が不正: {sig}")
    if sig == "smell":
        i.pop("condition", None)
    else:
        want = SIG2COND[sig]
        if i.get("condition") and i["condition"] != want:
            die(f"{where} {i['id']}: signal {sig} なのに condition が {i['condition']} (期待 {want})")
        i["condition"] = want
    i["location"] = norm_location(i.get("location", {"file": "(不明)"}))
    i.setdefault("depends_on", [])
    i.setdefault("root_cause", "")
    return i


def main(argv: list[str]) -> None:
    import argparse
    ap = argparse.ArgumentParser(description="elegant-review の再検証 3 lane をまとめる")
    ap.add_argument("run_dir")
    ap.add_argument("reeval_dir")
    ap.add_argument("--iter", type=int, required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    run_dir, reeval_dir, n, write = a.run_dir, a.reeval_dir, a.iter, a.write
    prev_name = f"findings-iter{n - 1}.json"
    prior_path = os.path.join(run_dir, prev_name)
    if not os.path.exists(prior_path):
        prior_path = os.path.join(run_dir, "findings.json")
    prior = load(prior_path)

    prior_by_id: dict[str, tuple[int, dict]] = {}
    for pf in prior["paradigm_findings"]:
        for iss in pf["issues"]:
            if iss["id"] in prior_by_id:
                die(f"前の反復に id の重複: {iss['id']}")
            prior_by_id[iss["id"]] = (pf["paradigm_id"], iss)

    lanes = {}
    for lane in LANES:
        p = os.path.join(reeval_dir, f"out-{lane}.json")
        if not os.path.exists(p):
            die(f"lane の結果が無い: {p}")
        lanes[lane] = load(p)

    # 前の反復の判定: 全 id がちょうど 1 回
    verdicts: dict[str, dict] = {}
    for lane, out in lanes.items():
        for v in out.get("prior_issue_verdicts", []):
            vid = v.get("id")
            if vid not in prior_by_id:
                die(f"{lane}: 前の反復に無い id を判定した: {vid}")
            if vid in verdicts:
                die(f"{vid} が 2 回判定された ({verdicts[vid]['lane']} と {lane})")
            if v.get("verdict") not in VERDICTS:
                die(f"{lane} {vid}: verdict が不正: {v.get('verdict')}")
            if v["verdict"] in ("open", "partial") and not v.get("remaining"):
                die(f"{lane} {vid}: {v['verdict']} なのに remaining が無い")
            verdicts[vid] = {**v, "lane": lane}
    missing = sorted(set(prior_by_id) - set(verdicts))
    if missing:
        die(f"判定の無い前の反復の指摘: {missing}")

    # 新しい paradigm_findings
    new_pf: dict[int, dict] = {}
    for lane, out in lanes.items():
        agent, ids = LANES[lane]
        got = {}
        for pf in out.get("paradigm_findings", []):
            pid = int(pf["paradigm_id"])
            if pid not in ids:
                die(f"{lane}: 担当外の paradigm_id {pid}")
            if pid in got:
                die(f"{lane}: paradigm_id {pid} が 2 回")
            if pf.get("agent") != agent:
                pf["agent"] = agent
            pf["issues"] = [norm_issue(i, f"{lane}/p{pid}") for i in pf.get("issues", [])]
            if not pf.get("observations"):
                die(f"{lane}/p{pid}: observations が空")
            for c in ("C1", "C2", "C3", "C4"):
                cm = pf.get("condition_matrix", {}).get(c)
                if not cm or cm.get("verdict") not in ("PASS", "FAIL", "PARTIAL") or not cm.get("evidence"):
                    die(f"{lane}/p{pid}: condition_matrix.{c} が不正")
            got[pid] = pf
        lack = sorted(set(ids) - set(got))
        if lack:
            die(f"{lane}: paradigm が足りない: {lack}")
        # 持ち越し・統合・表の合わせ込みは写しの側で行い、findings-phase2-<lane> にはレーンの結果だけを残す
        new_pf.update(copy.deepcopy(got))

    # paradigm_name / label / category は前の反復の値を正とする (lane の書き間違いを持ち込まない)
    prior_pf = {pf["paradigm_id"]: pf for pf in prior["paradigm_findings"]}
    for pid, pf in new_pf.items():
        base = prior_pf[pid]
        if pf.get("paradigm_name") not in (base["paradigm_name"], base.get("paradigm_label")):
            print(f"WARN p{pid}: paradigm_name {pf.get('paradigm_name')!r} を {base['paradigm_name']!r} に直す")
        pf["paradigm_name"] = base["paradigm_name"]
        if base.get("paradigm_label"):
            pf["paradigm_label"] = base["paradigm_label"]
        pf["category"] = base["category"]

    # 持ち越し
    carried = []
    for vid, v in sorted(verdicts.items()):
        if v["verdict"] not in CARRY:
            continue
        pid, old = prior_by_id[vid]
        rest = v.get("remaining") or v.get("reason") or ""
        iss = dict(old)
        iss["description"] = f"(反復 {n}: {CARRY[v['verdict']]}) {rest}"
        new_pf[pid]["issues"].append(iss)
        carried.append(vid)

    # orchestrator の指摘
    orch_path = os.path.join(reeval_dir, "orchestrator-issues.json")
    orch_ids = []
    if os.path.exists(orch_path):
        for e in load(orch_path):
            pid = int(e["paradigm_id"])
            iss = norm_issue(e["issue"], f"orchestrator/p{pid}")
            new_pf[pid]["issues"].append(iss)
            orch_ids.append(iss["id"])

    # 重複の統合
    dedup_path = os.path.join(reeval_dir, "dedup.json")
    merged = []
    if os.path.exists(dedup_path):
        for d in load(dedup_path):
            drop, keep = d["drop"], d["keep"]
            loc_drop = loc_keep = None
            for pid, pf in new_pf.items():
                for idx, iss in enumerate(pf["issues"]):
                    if iss["id"] == drop:
                        loc_drop = (pid, idx, iss)
                    if iss["id"] == keep:
                        loc_keep = (pid, idx, iss)
            if not loc_drop or not loc_keep:
                die(f"dedup の id が見つからない: {drop} → {keep}")
            dropped, kept = loc_drop[2], loc_keep[2]
            if SEVERITIES.index(dropped["severity"]) > SEVERITIES.index(kept["severity"]):
                kept["severity"] = dropped["severity"]
            kept["description"] += f" (統合: {drop} も同じ問題を指していた)"
            new_pf[loc_drop[0]]["issues"].pop(loc_drop[1])
            merged.append({"dropped": drop, "kept": keep})

    # id の重複
    all_ids = Counter(i["id"] for pf in new_pf.values() for i in pf["issues"])
    dup = [k for k, c in all_ids.items() if c > 1]
    if dup:
        die(f"id の重複: {dup}")

    # schema (findings.schema.json) に書き方を合わせる。中身は変えず、直した記録を残す
    schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 5,
                               "plugins/harness-creator/skills/run-elegant-review/schemas/findings.schema.json")
    pf_schema = load(os.path.normpath(schema_path))["definitions"]["paradigm_finding"]["properties"]
    buckets = pf_schema["issues"]["items"]["properties"]["bucket"]["enum"]
    normalized = []
    for pid in sorted(new_pf):
        pf = new_pf[pid]
        tv = pf.get("template_variables")
        if isinstance(tv, dict):
            pf["template_variables"] = [f"{k}: {v}" for k, v in tv.items()]
            normalized.append({"paradigm_id": pid, "field": "template_variables",
                               "from": "object", "to": "array of 'name: meaning'"})
        for i in pf["issues"]:
            if "bucket" in i and i["bucket"] not in buckets:
                normalized.append({"paradigm_id": pid, "issue": i["id"], "field": "bucket",
                                   "from": i["bucket"], "to": "other"})
                i["bucket"] = "other"
    for x in normalized:
        print(f"WARN p{x['paradigm_id']}: {x.get('issue', '')} {x['field']} を schema に合わせた ({x['from']} → {x['to']})")

    # 表 (condition_matrix) を、その思考法に残った指摘に合わせる
    where ={i["id"]: (pid, i) for pid, pf in new_pf.items() for i in pf["issues"]}
    dropped_to = {m["dropped"]: m["kept"] for m in merged}

    def why_not_here(evidence: list[str]) -> str:
        parts = []
        for x in sorted(set(re.findall(r"F-\d{4}", " ".join(evidence)))):
            if x in dropped_to:
                k = dropped_to[x]
                parts.append(f"{x} は {k} に統合し、p{where[k][0]} で数える")
            elif x in where:
                pid2, i2 = where[x]
                if i2.get("condition_signal") == "smell":
                    parts.append(f"{x} は smell (警告枠) なので、条件を止めない")
                else:
                    parts.append(f"{x} は p{pid2} で数える")
            else:
                parts.append(f"{x} は今回の指摘に無い")
        return "、".join(parts) or "根拠に指摘の id が無い"

    reconciled = []
    for pid in sorted(new_pf):
        pf = new_pf[pid]
        own: dict[str, list[str]] = {}
        for i in pf["issues"]:
            if i.get("condition"):
                own.setdefault(i["condition"], []).append(i["id"])
        for c in ("C1", "C2", "C3", "C4"):
            cell = pf["condition_matrix"][c]
            lane_v = cell["verdict"]
            if lane_v in ("FAIL", "PARTIAL") and c not in own:
                new_v = "PASS"
                note = f"(merge で表を指摘に合わせた) レーンの判定は {lane_v}。{why_not_here(cell['evidence'])}"
            elif lane_v == "PASS" and c in own:
                held = [x for x in own[c] if x in carried and verdicts[x]["verdict"] in ("partial", "needs_human")]
                new_v = "PARTIAL" if held == own[c] else "FAIL"
                note = ("(merge で表を指摘に合わせた) レーンの判定は PASS。"
                        + "、".join(f"{x} ({verdicts[x]['verdict'] if x in carried else '今回の指摘'})"
                                   for x in own[c]) + " がこの思考法に残る")
            else:
                continue
            new_cell = {**cell, "verdict": new_v, "evidence": [note, *cell["evidence"]]}
            if "violation_count" in cell:
                new_cell["violation_count"] = len(own.get(c, []))
            pf["condition_matrix"][c] = new_cell
            reconciled.append({"paradigm_id": pid, "condition": c, "lane_verdict": lane_v,
                               "merged_verdict": new_v, "note": note})

    # 4 条件を数え直す
    four = {}
    for c in ("C1", "C2", "C3", "C4"):
        ev = [f"{i['id']} {i['location'].get('file')}:{i['location'].get('line', '')}".rstrip(":")
              for pid in sorted(new_pf) for i in new_pf[pid]["issues"] if i.get("condition") == c]
        four[c] = {"verdict": "FAIL" if ev else "PASS",
                   "evidence": ev or [f"{COND_LABEL[c]} に当たる指摘は 0 件"],
                   "violation_count": len(ev)}
    fail = any(v["verdict"] == "FAIL" for v in four.values())

    pfs = [new_pf[pid] for pid in sorted(new_pf)]
    out = {
        "version": 1,
        "target": {**prior["target"], "reviewed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
        "loop_count": n - 1,
        "run_status": "incomplete" if fail else "complete",
        "paradigm_findings": pfs,
        "thought_method_coverage": {"used": [pf["paradigm_name"] for pf in pfs],
                                    "skipped_with_reason": [], "total": 30},
        "four_conditions": four,
        "variable_abstraction": prior.get("variable_abstraction", []),
        "total_score": round(sum(pf["score"] for pf in pfs) / len(pfs), 3),
    }
    if len(set(out["thought_method_coverage"]["used"])) != 30:
        die("思考法が 30 件一意でない")

    sig = Counter(i["condition_signal"] for pf in pfs for i in pf["issues"])
    vc = Counter(v["verdict"] for v in verdicts.values())
    print(f"反復 {n}: 前の指摘 {len(prior_by_id)} 件の判定 {dict(vc)}")
    print(f"  持ち越し {len(carried)} 件 / orchestrator {len(orch_ids)} 件 / 統合 {len(merged)} 件"
          f" / 表を合わせたマス {len(reconciled)} 個")
    print(f"  指摘の合計 {sum(len(pf['issues']) for pf in pfs)} 件 signal {dict(sig)}")
    print("  4 条件:", {c: f"{v['verdict']}({v['violation_count']})" for c, v in four.items()})
    print(f"  run_status {out['run_status']} total_score {out['total_score']}")

    if not write:
        print("(--write なしなので書かない)")
        return
    snap = os.path.join(run_dir, prev_name)
    if not os.path.exists(snap):
        dump(snap, prior)
    for lane, lo in lanes.items():
        dump(os.path.join(run_dir, f"findings-phase2-{lane}-iter{n}.json"), lo)
    dump(os.path.join(run_dir, f"prior-issue-verdicts-iter{n}.json"), {
        "iteration": n,
        "prior_source": os.path.basename(prior_path),
        "verdicts": [verdicts[k] for k in sorted(verdicts)],
        "orchestrator_issues": orch_ids,
        "merged_duplicates": merged,
        "matrix_reconciliation": reconciled,
        "schema_normalization": normalized,
    })
    dump(os.path.join(run_dir, "findings.json"), out)
    print("書いた: findings.json ほか")


if __name__ == "__main__":
    main(sys.argv[1:])
