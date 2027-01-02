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
#   - argv: --assessment ASSESSMENT_JSON|- --draft-hash HEX64 --draft-dir DIR --out-dir ABS_DIR [--evaluated-at ISO8601]
#   - stdin: --assessment - のとき assessment JSON (一時ファイルを作らずに渡す経路)
# outputs:
#   - stdout: verdict サマリ (JSON)
#   - stderr: FAIL 理由 / assessment 構造違反
#   - exit: 0=PASS(receipt 書込) / 1=FAIL(receipt 書込) / 2=usage・--out-dir が空か相対・draft 検証失敗・構造違反・URL 混入・receipt 既存 (receipt 非書込)
# contexts: [E]
# network: false
# write-scope: --out-dir (ESB_VERDICT_DIR) 配下の <draft_hash>.verdict.json のみ (既存なら上書きせず exit 2)
# dependencies: []
# requires-python: ">=3.10"
# ///
"""draft_hash 束縛 verdict の決定論発行 (stdlib 完結・network なし・被評価物 非書込)。

PASS の必要十分条件 (全て成立で PASS、1 つでも欠ければ FAIL):
  1. gate_results.mermaid_validate.status == "pass"        (C10 共有ゲート exit0)
  2. gate_results.doc_emit_check_screens.status == "pass"  (C11 共有ゲート exit0)
  3. recount.orphan_count == 0 かつ recount.agrees_with_gate == true (非共有再計数=common-mode 破り)
  4. findings に severity=="high" が 0 件                    (意味判定の致命指摘なし)
  5. observation_completeness.silent_gaps == 0 かつ key_screen_gaps == 0 (無言欠落/鍵画面 gap なし)。
     鍵画面の出所 site_inventory.key_screens が無い draft は 0 と記録せず key_screen_gaps=null とし、
     CL-2 の finding で出所不在を明示する (null で CL-2 finding が無ければ構造違反)。null は gap を
     数えられないことの明示でこの条件では止めず、出所不在は medium の CL-2 finding として receipt に残る
  6. 検証済み draft の台帳で、request/byte/pages の消費が試行の記録と一致して limits の内にあり
     (within_budget)、対象 origin へ並列 1・最小間隔・Retry-After を守って 403 と Retry-After の無い
     429 の後に送っていない (concurrency_ok)。台帳の欠け・停止条件の不整合は両方を false にする。
     assessment の load_policy_result は構造だけを検査し、判定と receipt には台帳から再計算した値を使う
  7. reconstruction.top_level_missing == 0 / open_questions == 0 / scaffold_derivable == true

assessment のどの文字列にも http:// / https:// を入れない (C08 hook は Bash 文字列中の URL を fetch と
みなす)。loc は blueprint.json の JSON pointer、origin は host 名で書く。混入は exit 2 で receipt を書かない。
同じ draft_hash の receipt が既にあれば上書きせず exit 2 にする (1 draft_hash に verdict 1 本)。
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
# 鍵画面の出所 (site_inventory.key_screens) が無いことを示す CL-2 finding の loc。SKILL.md Gotcha 7 と同じ値。
KEY_SCREEN_SOURCE_LOC = "blueprint.json#/site_inventory"
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_URL_RE = re.compile(r"https?://", re.IGNORECASE)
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


def _load(source: str):
    """assessment JSON を読む。`-` は標準入力 (呼び出し側が一時ファイルを作らずに渡す経路)。"""
    if source == "-":
        try:
            return json.loads(sys.stdin.read())
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise UsageError(f"標準入力の assessment JSON を読めない: {exc}") from exc
    path = Path(source)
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


def _reject_urls(value, ctx="assessment"):
    """assessment 内の全文字列 (キーを含む) に URL が無いことを確かめる。"""
    if isinstance(value, str):
        if _URL_RE.search(value):
            raise UsageError(f"{ctx} に http(s):// が含まれる: loc は blueprint.json の JSON pointer、origin は host 名で書く")
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_urls(key, f"{ctx} のキー")
            _reject_urls(item, f"{ctx}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_urls(item, f"{ctx}[{index}]")


def _validate_assessment(assessment):
    _reject_urls(assessment)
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
    completeness = assessment["observation_completeness"]
    key_gaps = completeness.get("key_screen_gaps") if isinstance(completeness, dict) else None
    # key_screen_gaps=null は「鍵画面の出所 site_inventory.key_screens が無い」の明示。0 とは数えない。
    _require_fields(completeness, {"silent_gaps": int, "key_screen_gaps": int if key_gaps is not None else type(None),
                                   "reasoned_gaps": int}, "observation_completeness")
    if key_gaps is None and not any(f["criterion"] == "CL-2" and f["loc"] == KEY_SCREEN_SOURCE_LOC
                                    for f in assessment["findings"]):
        raise UsageError(f"key_screen_gaps=null (鍵画面の出所不在) には、loc {KEY_SCREEN_SOURCE_LOC} の CL-2 finding が必要")
    _require_fields(assessment["load_policy_result"], {"within_budget": bool, "concurrency_ok": bool, "notes": str},
                    "load_policy_result")
    _require_fields(assessment["recount"], {"orphan_count": int, "agrees_with_gate": bool, "observed_count": int, "palette_count": int}, "recount")
    _require_fields(assessment["reconstruction"], {"top_level_missing": int, "open_questions": int, "scaffold_derivable": bool}, "reconstruction")


def audit_network(ledger: dict) -> dict:
    def reject(reason: str) -> dict:
        return {"within_budget": False, "concurrency_ok": False, "notes": reason}

    if not isinstance(ledger, dict):
        return reject("完全な取得台帳がありません")
    attempts = ledger.get("network_attempts")
    origin = ledger.get("origin")
    if not isinstance(origin, str) or not isinstance(attempts, list):
        return reject("取得台帳に対象 origin または取得試行の一覧がありません")
    if ledger.get("synthetic") is not False:
        return reject("取得台帳が実際の取得を記録したものと確認できません")
    browser_rows = ledger.get("browser_render", [])
    if not isinstance(browser_rows, list):
        return reject("取得台帳のブラウザ再描画記録が一覧ではありません")
    snapshot_digests = ledger.get("snapshot_digests")
    if not isinstance(snapshot_digests, dict) or not snapshot_digests or any(
        not isinstance(digest, str) or not _HEX64_RE.fullmatch(digest) for digest in snapshot_digests.values()
    ):
        return reject("取得台帳のスナップショットのダイジェストが欠落しているか不正です")
    for capture in browser_rows:
        if not isinstance(capture, dict) or capture.get("mode") != "snapshot-offline":
            return reject("ブラウザ再描画元・スクリーンショットの取得記録を照合できません")
        # 再描画できなかった試み (rendered=false) は描画元を持たないことがある。持つなら照合し、成果物は持たせない。
        failed = (capture.get("rendered") is False and capture.get("status") == "browser-unavailable"
                  and capture.get("screenshot_sha256") is None)
        digest = capture.get("snapshot_sha256")
        url = capture.get("url")
        if (digest is not None or not failed) and (
                not isinstance(url, str) or not isinstance(digest, str) or digest != snapshot_digests.get(url)):
            return reject("ブラウザ再描画元の取得記録を照合できません")
    consumed, cumulative, limits, remaining = (
        ledger.get(key) for key in ("consumed_this_run", "cumulative", "limits", "remaining_after")
    )
    keys = ("requests", "bytes", "pages")
    for label, totals in (("今回の消費", consumed), ("累計", cumulative), ("上限", limits), ("残量", remaining)):
        if not isinstance(totals, dict) or any(type(totals.get(key)) is not int or totals[key] < 0 for key in keys):
            return reject(f"取得台帳の {label} に有効な request/byte/pages の値がありません")
    if any(consumed[key] > cumulative[key] or cumulative[key] + remaining[key] != limits[key] for key in keys):
        return reject("取得台帳の今回の消費・累計・残量・上限が一致しません")
    interval = ledger.get("min_interval_ms")
    required_interval = ledger.get("required_interval_ms")
    if type(required_interval) is not int or required_interval < 2000:
        return reject("取得台帳の必要最小間隔が 2000ms 以上の整数ではありません")
    if type(interval) is not int:
        return reject("取得台帳の最小間隔が整数ではありません")
    if interval < required_interval:
        return reject(f"取得台帳の最小間隔 {interval}ms が必要な {required_interval}ms を下回っています")
    budget_reset = ledger.get("budget_reset_on_retry")
    if budget_reset is True:
        return reject("再試行時に取得予算がリセットされる設定です")
    if budget_reset is not False:
        return reject("再試行時に取得予算を引き継ぐ設定を確認できません")
    count = len(attempts)
    stopped = ledger.get("stopped")
    if stopped is not None and (
        not isinstance(stopped, dict)
        or stopped.get("reason") not in ("budget-exhausted", "unstable-response", "scope-blocked", "403", "429")
    ):
        return reject("取得台帳の停止記録または停止理由が不正です")
    within_budget = count == consumed["requests"] == ledger.get("network_requests")
    static_bytes = 0
    next_allowed = None
    preflight = ledger.get("preflight")
    if not isinstance(preflight, dict) or type(preflight.get("requests")) is not int or preflight["requests"] not in (0, 1):
        return reject("robots.txt の事前確認の試行数を確認できません")
    if preflight["requests"] == 1:
        check = preflight.get("attempt")
        if not isinstance(check, dict) or check.get("origin") != origin:
            return reject("robots.txt の事前確認が対象 origin の試行と一致しません")
        start, end = check.get("started_ms"), check.get("ended_ms")
        if not all(type(tick) in (int, float) and math.isfinite(tick) for tick in (start, end)) or start > end:
            return reject("robots.txt の事前確認の開始時刻または終了時刻が不正です")
        if (type(check.get("bytes")) is not int or not 0 <= check["bytes"] <= 1_000_000
                or type(check.get("status")) is not int or check["status"] in (401, 403, 429)
                or not (check["status"] == 200 or 400 <= check["status"] < 500)):
            return reject("robots.txt の事前確認の応答サイズまたは HTTP 状態が許容範囲外です")
        if not preflight.get("reused"):
            next_allowed = end + interval
    timing_ok = True
    required_stop = None
    for index, entry in enumerate(attempts, start=1):
        if not isinstance(entry, dict) or entry.get("origin") != origin:
            return reject(f"取得試行 {index} が対象 origin の記録と一致しません")
        start, end, size = (entry.get(key) for key in ("started_ms", "ended_ms", "bytes"))
        if not all(type(tick) in (int, float) and math.isfinite(tick) for tick in (start, end)) or end < start:
            return reject(f"取得試行 {index} の開始時刻または終了時刻が不正です")
        if type(size) is not int or size < 0:
            return reject(f"取得試行 {index} の取得バイト数が不正です")
        if next_allowed is not None and start < next_allowed:
            timing_ok = False
        delay = entry.get("retry_after_ms")
        if delay is not None and (type(delay) not in (int, float) or not math.isfinite(delay) or delay < 0):
            return reject(f"取得試行 {index} の Retry-After が不正です")
        status = entry.get("status")
        if status is not None and (type(status) is not int or not 100 <= status <= 599):
            return reject(f"取得試行 {index} の HTTP 状態が不正です")
        if required_stop is None and index < count and (status == 403 or (status == 429 and delay is None)):
            required_stop = f"{status} 後の停止が必要な状態で取得を続けています"
        next_allowed = end + max(interval, delay or 0)
        static_bytes += size
    if stopped is not None and stopped.get("attempt_count") != count:
        return reject(required_stop or "停止記録の試行数が取得試行の一覧と一致しません")
    if stopped and stopped["reason"] == "budget-exhausted" and all(remaining[key] > 0 for key in keys):
        return reject("予算切れで停止した記録がありますが、取得予算は残っています")
    last_status = attempts[-1].get("status") if attempts else None
    if stopped and stopped["reason"] in ("403", "429") and str(last_status) != stopped["reason"]:
        return reject(required_stop or f"{stopped['reason']} による停止記録が最後の取得試行と一致しません")
    if attempts and last_status in (None, 403, 429) and not stopped:
        result = str(last_status) if last_status is not None else "応答を取得できなかった試行"
        return reject(required_stop or f"{result} 後の停止記録がありません")
    within_budget = within_budget and static_bytes == consumed["bytes"] and consumed["pages"] <= count
    notes = []
    if not within_budget:
        notes.append("request/byte/pages の消費と試行記録の一致・予算を確認できません")
    if not timing_ok:
        notes.append("対象 origin の並列 1・最小間隔・Retry-After を確認できません")
    if required_stop:
        notes.append(required_stop)
    return {
        "within_budget": within_budget, "concurrency_ok": timing_ok and required_stop is None,
        "notes": "。".join(notes) or "検証済み draft の取得台帳について件数・バイト数・間隔を照合した",
    }


def bind_screenshots(ledger, screens, visual_files) -> dict | None:
    """screens の PNG が C15 の記録 (``browser_render[]``) から来たかを照合し、合わなければ壊れた台帳を返す。

    ``source_url`` を持つ screen は (url, PNG の SHA-256) の組で、持たない screen は SHA-256 だけで照合する
    (C03 の screens[] 契約で ``source_url`` は任意)。壊れた台帳は ``audit_network`` で rejected になり、FAIL receipt に落ちる。
    """
    if not isinstance(ledger, dict):
        return ledger
    rows = ledger.get("browser_render")
    if not isinstance(rows, list):
        return ledger  # 型の破れは audit_network が rejected にする
    captures = {
        (row.get("url"), row.get("screenshot_sha256")) for row in rows
        if isinstance(row, dict) and isinstance(row.get("url"), str) and isinstance(row.get("screenshot_sha256"), str)
    }
    shas = {sha for _, sha in captures}
    files = visual_files if isinstance(visual_files, dict) else {}
    for screen in screens if isinstance(screens, list) else []:
        screenshot = files.get(screen.get("screenshot_ref")) if isinstance(screen, dict) else None
        if not screenshot:
            continue
        url = screen.get("source_url")
        if ((url, screenshot) not in captures) if isinstance(url, str) else (screenshot not in shas):
            return {**ledger, "browser_render": [{}]}
    return ledger


def decide(assessment: dict, ledger: dict | None = None) -> tuple[str, list[str]]:
    """PASS/FAIL と FAIL 理由リストを決定論で返す。"""
    return _decide(assessment, audit_network(ledger))


def _decide(assessment: dict, load_policy: dict) -> tuple[str, list[str]]:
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

    if not (load_policy["within_budget"] and load_policy["concurrency_ok"]):
        reasons.append(load_policy["notes"])

    rec = assessment["reconstruction"]
    if rec.get("top_level_missing"):
        reasons.append(f"最小スカフォールド逆テスト: top-level 必須欠落 {rec.get('top_level_missing')} 件")
    if rec.get("open_questions"):
        reasons.append(f"最小スカフォールド逆テスト: 未回答質問 {rec.get('open_questions')} 件")
    if rec.get("scaffold_derivable") is not True:
        reasons.append("最小スカフォールド骨子を追加ヒアリングなしで導出できない")

    return ("FAIL" if reasons else "PASS"), reasons


def build_receipt(assessment: dict, draft_hash: str, evaluated_at: str, ledger: dict | None = None) -> dict:
    load_policy = audit_network(ledger)
    verdict, reasons = _decide(assessment, load_policy)
    return {
        "schema_version": SCHEMA_VERSION,
        "verdict": verdict,
        "draft_hash": draft_hash,
        "evaluated_at": evaluated_at,
        "evaluator": EVALUATOR,
        "findings": assessment["findings"],
        "fail_reasons": reasons,
        "observation_completeness": assessment["observation_completeness"],
        "load_policy_result": load_policy,
        "gate_results": assessment["gate_results"],
        "recount": assessment["recount"],
        "reconstruction": assessment["reconstruction"],
    }


def run(args) -> int:
    draft_hash = str(args.draft_hash).strip().lower()
    if not _HEX64_RE.match(draft_hash):
        raise UsageError(f"--draft-hash が 64 桁 hex でない: {args.draft_hash}")
    if not args.out_dir or not Path(args.out_dir).is_absolute():
        raise UsageError(f"--out-dir は ESB_VERDICT_DIR の absolute path にする (空・相対 path は受け付けない): {args.out_dir!r}")
    assessment = _load(args.assessment)
    _validate_assessment(assessment)  # draft を検証し直す前に、構造違反・URL 混入を exit 2 で止める
    doc_emit = Path(__file__).resolve().parents[3] / "scripts" / "doc-emit.py"
    verified = subprocess.run(
        [sys.executable, "-I", str(doc_emit), "--verify-draft", args.draft_dir, "--with-blueprint"],
        capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
    )
    if verified.returncode:
        raise UsageError(verified.stderr.strip() or "draft を検証できません")
    source = json.loads(verified.stdout)
    if source.get("draft_hash") != draft_hash:
        raise UsageError("draft の検証 hash と評価対象が一致しません")
    ledger = bind_screenshots(source["blueprint"].get("request_ledger"), source["blueprint"].get("screens"),
                              source.get("visual_files"))

    evaluated_at = args.evaluated_at or datetime.now(JST).isoformat(timespec="seconds")
    receipt = build_receipt(assessment, draft_hash, evaluated_at, ledger)
    verdict, reasons = receipt["verdict"], receipt["fail_reasons"]

    out_dir = Path(args.out_dir)
    receipt_path = out_dir / f"{draft_hash}.verdict.json"
    if receipt_path.exists():
        raise UsageError(f"receipt が既にある (上書きしない・1 draft_hash に verdict 1 本): {receipt_path}")
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        with receipt_path.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    except FileExistsError as exc:
        raise UsageError(f"receipt が既にある (上書きしない・1 draft_hash に verdict 1 本): {receipt_path}") from exc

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
    ap.add_argument("--assessment", required=True,
                    help="R1-evaluate が組み立てた集約 assessment JSON のパス。`-` なら標準入力から読む")
    ap.add_argument("--draft-hash", required=True, help="評価対象の draft_hash (C01 sink-status.json の値)")
    ap.add_argument("--draft-dir", required=True, help="台帳を含む blueprint draft のディレクトリ")
    ap.add_argument("--out-dir", required=True,
                    help="ESB_VERDICT_DIR の absolute path。空・相対 path は exit 2 (cwd 相対では呼び出し側が receipt を読む場所とずれうる)")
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
