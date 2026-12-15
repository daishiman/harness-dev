#!/usr/bin/env python3
# /// script
# name: emit-verdict
# purpose: C02 (assign-blueprint-fidelity-evaluator) の verdict 発行器。R1-evaluate が組み立てた
#          集約 assessment JSON (findings/observation_completeness/load_policy_result/gate_results/
#          recount/reconstruction) へ決定論規則を適用して PASS/FAIL を確定し、draft_hash に束縛した
#          verdict receipt を ESB_VERDICT_DIR へ書く。採点者が恣意的に verdict を決めず、gate 結果と
#          findings から機械規則で導出する (anti-Goodhart)。fail-fast != silent-fail: FAIL でも receipt
#          を発行し、`/extract-blueprint` の Step3 が FAIL の理由を読めるようにする。
# inputs:
#   - argv: --assessment ASSESSMENT_JSON --draft-hash HEX64 --out-dir DIR [--evaluated-at ISO8601]
# outputs:
#   - stdout: verdict サマリ (JSON)
#   - stderr: FAIL 理由 / assessment 構造違反
#   - exit: 0=PASS(receipt 書込) / 1=FAIL(receipt 書込) / 2=usage or 構造違反
# contexts: [E]
# network: false
# write-scope: --out-dir (ESB_VERDICT_DIR) 配下の <draft_hash>.verdict.json のみ
# dependencies: []
# requires-python: ">=3.10"
# ///
"""draft_hash 束縛 verdict の決定論発行 (stdlib 完結・network なし・被評価物 非書込)。

PASS の必要十分条件 (全て成立で PASS、1 つでも欠ければ FAIL):
  1. gate_results.mermaid_validate.status == "pass"        (C10 共有ゲート exit0)
  2. gate_results.doc_emit_check_screens.status == "pass"  (C11 共有ゲート exit0)
  3. recount.orphan_count == 0 かつ recount.agrees_with_gate == true (非共有再計数=common-mode 破り)
  4. findings に severity=="high" が 0 件                    (意味判定の致命指摘なし)
  5. observation_completeness.silent_gaps == 0 かつ key_screen_gaps == 0 (無言欠落/鍵画面 gap なし)
  6. 検証済み draft の台帳が request/byte/pages・取得間隔・停止条件の順守を示す
  7. reconstruction.top_level_missing == 0 / open_questions == 0 / scaffold_derivable == true
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA_VERSION = "1.0.0"
EVALUATOR = "assign-blueprint-fidelity-evaluator"
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
JST = timezone(timedelta(hours=9))

# assessment に必須のトップレベルキー。
_REQUIRED = (
    "findings",
    "observation_completeness",
    "load_policy_result",
    "gate_results",
    "recount",
    "reconstruction",
)


class UsageError(Exception):
    """argv/assessment 構造起因の usage エラー (exit 2)。"""


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise UsageError(f"入力ファイルが存在しない: {path}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise UsageError(f"入力 JSON を読めない: {path}: {exc}") from exc


def _require_fields(obj, fields, ctx, *, optional=None):
    if not isinstance(obj, dict):
        raise UsageError(f"{ctx} が object でない")
    optional = optional or {}
    missing = fields.keys() - obj.keys()
    extra = obj.keys() - fields.keys() - optional.keys()
    if missing or extra:
        raise UsageError(f"{ctx} の項目が不正: 欠落 {sorted(missing)}、余分 {sorted(extra)}")
    for key, value in obj.items():
        expected = (fields | optional)[key]
        if type(value) is not expected:
            raise UsageError(f"{ctx}.{key} は {expected.__name__} が必要")
        if expected is int and key != "exit_code" and value < 0:
            raise UsageError(f"{ctx}.{key} は 0 以上が必要")


def _validate_assessment(assessment):
    _require_fields(assessment, {key: list if key == "findings" else dict for key in _REQUIRED}, "assessment")
    for index, finding in enumerate(assessment["findings"]):
        _require_fields(finding, dict.fromkeys(("id", "severity", "loc", "reason", "criterion"), str), f"findings[{index}]")
        if finding["severity"] not in {"high", "medium", "low"} or not re.fullmatch(r"CL-[0-9]+", finding["criterion"]):
            raise UsageError(f"findings[{index}] の severity または criterion が不正")
    gates = assessment["gate_results"]
    _require_fields(gates, {"mermaid_validate": dict, "doc_emit_check_screens": dict}, "gate_results")
    for key, gate in gates.items():
        _require_fields(gate, {"status": str, "exit_code": int}, key, optional={"violations": list})
        if (gate["status"] not in {"pass", "fail"} or (gate["status"] == "pass") != (gate["exit_code"] == 0)
                or any(not isinstance(item, str) for item in gate.get("violations", []))):
            raise UsageError(f"{key} の status と exit_code、または violations が不正")
    _require_fields(assessment["observation_completeness"], dict.fromkeys(("silent_gaps", "key_screen_gaps", "reasoned_gaps"), int), "observation_completeness")
    _require_fields(assessment["load_policy_result"], {"within_budget": bool, "concurrency_ok": bool, "notes": str},
                    "load_policy_result", optional={"screenshot_budget_ok": bool})
    _require_fields(assessment["recount"], {"orphan_count": int, "agrees_with_gate": bool, "observed_count": int, "palette_count": int}, "recount")
    _require_fields(assessment["reconstruction"], {"top_level_missing": int, "open_questions": int, "scaffold_derivable": bool}, "reconstruction")


def audit_network(ledger: dict) -> dict:
    rejected = {"within_budget": False, "concurrency_ok": False, "notes": "完全な取得台帳がありません"}
    if not isinstance(ledger, dict):
        return rejected
    attempts = ledger.get("network_attempts")
    origin = ledger.get("origin")
    if not isinstance(origin, str) or not isinstance(attempts, list) or ledger.get("synthetic") is not False:
        return rejected
    browser_rows = ledger.get("browser_render", [])
    if not isinstance(browser_rows, list):
        return rejected
    snapshot_digests = ledger.get("snapshot_digests")
    if not isinstance(snapshot_digests, dict) or not snapshot_digests or any(
        not isinstance(digest, str) or not _HEX64_RE.fullmatch(digest) for digest in snapshot_digests.values()
    ):
        return rejected
    for capture in browser_rows:
        if (
            not isinstance(capture, dict) or capture.get("mode") != "snapshot-offline"
            or not isinstance(capture.get("snapshot_sha256"), str)
            or capture["snapshot_sha256"] != snapshot_digests.get(capture.get("url"))
        ):
            return {**rejected, "notes": "ブラウザ再描画元の取得記録を照合できません"}
    consumed, cumulative, limits, remaining = (
        ledger.get(key) for key in ("consumed_this_run", "cumulative", "limits", "remaining_after")
    )
    keys = ("requests", "bytes", "pages")
    for totals in (consumed, cumulative, limits, remaining):
        if not isinstance(totals, dict) or any(type(totals.get(key)) is not int or totals[key] < 0 for key in keys):
            return rejected
    if any(consumed[key] > cumulative[key] or cumulative[key] + remaining[key] != limits[key] for key in keys):
        return rejected
    interval = ledger.get("min_interval_ms")
    required_interval = ledger.get("required_interval_ms")
    if (type(required_interval) is not int or required_interval < 2000 or type(interval) is not int
            or interval < required_interval or ledger.get("budget_reset_on_retry") is not False):
        return rejected
    count = len(attempts)
    stopped = ledger.get("stopped")
    if stopped is not None and (
        not isinstance(stopped, dict) or stopped.get("attempt_count") != count
        or stopped.get("reason") not in ("budget-exhausted", "unstable-response", "scope-blocked", "403", "429")
    ):
        return rejected
    within_budget = count == consumed["requests"] == ledger.get("network_requests")
    static_bytes = 0
    next_allowed = None
    preflight = ledger.get("preflight")
    if not isinstance(preflight, dict) or type(preflight.get("requests")) is not int or preflight["requests"] not in (0, 1):
        return rejected
    if preflight["requests"] == 1:
        check = preflight.get("attempt")
        if not isinstance(check, dict) or check.get("origin") != origin:
            return rejected
        start, end = check.get("started_ms"), check.get("ended_ms")
        if not all(type(tick) in (int, float) and math.isfinite(tick) for tick in (start, end)) or start > end:
            return rejected
        if (type(check.get("bytes")) is not int or not 0 <= check["bytes"] <= 1_000_000
                or type(check.get("status")) is not int or check["status"] in (401, 403, 429)
                or not (check["status"] == 200 or 400 <= check["status"] < 500)):
            return rejected
        if not preflight.get("reused"):
            next_allowed = end + interval
    concurrency_ok = True
    for entry in attempts:
        if not isinstance(entry, dict) or entry.get("origin") != origin:
            return rejected
        start, end, size = (entry.get(key) for key in ("started_ms", "ended_ms", "bytes"))
        if not all(type(tick) in (int, float) and math.isfinite(tick) for tick in (start, end)):
            return rejected
        if end < start or type(size) is not int or size < 0:
            return rejected
        if next_allowed is not None and start < next_allowed:
            concurrency_ok = False
        delay = entry.get("retry_after_ms")
        if delay is not None and (type(delay) not in (int, float) or not math.isfinite(delay) or delay < 0):
            return rejected
        status = entry.get("status")
        if status is not None and (type(status) is not int or not 100 <= status <= 599):
            return rejected
        if status == 403 or (status == 429 and delay is None):
            next_allowed = math.inf
        else:
            next_allowed = end + max(interval, delay or 0)
        static_bytes += size
    if stopped and stopped["reason"] == "budget-exhausted" and all(remaining[key] > 0 for key in keys):
        return rejected
    if stopped and stopped["reason"] in ("403", "429") and (
        not attempts or str(attempts[-1]["status"]) != stopped["reason"]
    ):
        return rejected
    if attempts and attempts[-1]["status"] in (None, 403, 429) and not stopped:
        return rejected
    within_budget = within_budget and static_bytes == consumed["bytes"] and consumed["pages"] <= count
    return {
        "within_budget": within_budget, "concurrency_ok": concurrency_ok,
        "notes": "検証済み draft の取得台帳について件数・バイト数・間隔を照合した",
    }


def decide(assessment: dict, ledger: dict | None = None) -> tuple[str, list[str]]:
    """PASS/FAIL と FAIL 理由リストを決定論で返す。"""
    _validate_assessment(assessment)
    reasons: list[str] = []

    gates = assessment["gate_results"]
    for gate_key, label in (
        ("mermaid_validate", "C10 mermaid-validate"),
        ("doc_emit_check_screens", "C11 doc-emit --check-screens"),
    ):
        gate = gates[gate_key]
        if gate["status"] != "pass":
            reasons.append(f"{label} が pass でない (exit_code={gate['exit_code']})")

    rc = assessment["recount"]
    if rc.get("orphan_count") != 0:
        reasons.append(f"非共有再計数で palette 孤児 {rc.get('orphan_count')} 件検出")
    if rc.get("agrees_with_gate") is not True:
        reasons.append("非共有再計数が C11 判定と不一致 (common-mode 誤りの疑い)")

    findings = assessment["findings"]
    highs = [f for f in findings if f["severity"] == "high"]
    if highs:
        ids = ", ".join(str(f.get("id") or f.get("criterion") or "?") for f in highs)
        reasons.append(f"high severity finding {len(highs)} 件 ({ids})")

    oc = assessment["observation_completeness"]
    if oc.get("silent_gaps"):
        reasons.append(f"無言欠落 {oc.get('silent_gaps')} 件 (not_observed+reason でない未取得 field)")
    if oc.get("key_screen_gaps"):
        reasons.append(f"鍵画面 gap {oc.get('key_screen_gaps')} 件")

    lp = audit_network(ledger)
    for flag, label in (
        ("within_budget", "request/byte budget"),
        ("concurrency_ok", "対象 origin 並列 1"),
    ):
        if lp.get(flag) is not True:
            reasons.append(f"低負荷 policy 違反: {label} 未充足")

    rec = assessment["reconstruction"]
    if rec.get("top_level_missing"):
        reasons.append(f"最小スカフォールド逆テスト: top-level 必須欠落 {rec.get('top_level_missing')} 件")
    if rec.get("open_questions"):
        reasons.append(f"最小スカフォールド逆テスト: 未回答質問 {rec.get('open_questions')} 件")
    if rec.get("scaffold_derivable") is not True:
        reasons.append("最小スカフォールド骨子を追加ヒアリングなしで導出できない")

    return ("FAIL" if reasons else "PASS"), reasons


def build_receipt(assessment: dict, draft_hash: str, evaluated_at: str, ledger: dict | None = None) -> dict:
    verdict, _ = decide(assessment, ledger)
    return {
        "schema_version": SCHEMA_VERSION,
        "verdict": verdict,
        "draft_hash": draft_hash,
        "evaluated_at": evaluated_at,
        "evaluator": EVALUATOR,
        "findings": assessment["findings"],
        "observation_completeness": assessment["observation_completeness"],
        "load_policy_result": audit_network(ledger),
        "gate_results": assessment["gate_results"],
        "recount": assessment["recount"],
        "reconstruction": assessment["reconstruction"],
    }


def run(args) -> int:
    draft_hash = str(args.draft_hash).strip().lower()
    if not _HEX64_RE.match(draft_hash):
        raise UsageError(f"--draft-hash が 64 桁 hex でない: {args.draft_hash}")
    assessment = _load(Path(args.assessment))
    doc_emit = Path(__file__).resolve().parents[3] / "scripts" / "doc-emit.py"
    verified = subprocess.run(
        [sys.executable, str(doc_emit), "--verify-draft", args.draft_dir, "--with-blueprint"],
        capture_output=True, text=True, check=False,
    )
    if verified.returncode:
        raise UsageError(verified.stderr.strip() or "draft を検証できません")
    source = json.loads(verified.stdout)
    if source.get("draft_hash") != draft_hash:
        raise UsageError("draft の検証 hash と評価対象が一致しません")
    ledger = source["blueprint"].get("request_ledger")
    if isinstance(ledger, dict):
        captures = {
            (row.get("url"), row.get("screenshot_sha256"))
            for row in ledger.get("browser_render", []) if isinstance(row, dict)
            and isinstance(row.get("url"), str) and isinstance(row.get("screenshot_sha256"), str)
        }
        for screen in source["blueprint"].get("screens", []):
            screenshot = source["visual_files"].get(screen.get("screenshot_ref"))
            if screenshot and (screen.get("source_url"), screenshot) not in captures:
                ledger = {**ledger, "browser_render": [{}]}
                break

    evaluated_at = args.evaluated_at or datetime.now(JST).isoformat(timespec="seconds")
    receipt = build_receipt(assessment, draft_hash, evaluated_at, ledger)
    verdict, reasons = decide(assessment, ledger)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = out_dir / f"{draft_hash}.verdict.json"
    receipt_path.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    summary = {
        "verdict": verdict,
        "draft_hash": draft_hash,
        "receipt_path": str(receipt_path),
        "fail_reasons": reasons,
        "finding_counts": _severity_counts(assessment["findings"]),
    }
    sys.stdout.write(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    if verdict == "FAIL":
        for r in reasons:
            sys.stderr.write("FAIL: " + r + "\n")
        return 1
    return 0


def _severity_counts(findings) -> dict:
    counts = {"high": 0, "medium": 0, "low": 0}
    for f in findings if isinstance(findings, list) else []:
        sev = f.get("severity") if isinstance(f, dict) else None
        if sev in counts:
            counts[sev] += 1
    return counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="draft_hash 束縛 verdict を決定論規則で発行し ESB_VERDICT_DIR へ書く",
        add_help=True,
    )
    ap.add_argument("--assessment", required=True, help="R1-evaluate が組み立てた集約 assessment JSON")
    ap.add_argument("--draft-hash", required=True, help="評価対象の draft_hash (C01 sink-status.json の値)")
    ap.add_argument("--draft-dir", required=True, help="台帳を含む blueprint draft のディレクトリ")
    ap.add_argument("--out-dir", default=".esb-verdict", help="ESB_VERDICT_DIR (既定 .esb-verdict)")
    ap.add_argument("--evaluated-at", default=None, help="ISO8601 (既定は実行時刻 JST)")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return 2
    try:
        return run(args)
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
