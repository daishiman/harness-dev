#!/usr/bin/env python3
# /// script
# name: check-triage-complete
# purpose: C10 close 前共有ゲート。対象 issue の完全 diff triage-report・独立 triage-verdict・sync-proposal・独立 sync-audit-verdict・明示承認・実ファイル post-image を突合し、applied_verified または independently_verified_no_change のみ OK として proposal-only/未承認/未適用/hash 不一致/verdict FAIL/agree false を fail-closed で拒否する。
# inputs:
#   - argv: --issue NUMBER --triage-report FILE --triage-verdict FILE --sync-proposal FILE --sync-audit-verdict FILE --target-root DIR
# outputs:
#   - stdout: JSON {result, status, reasons} (result=OK|INCOMPLETE, status=applied_verified|independently_verified_no_change|理由)
#   - stderr: schema/close violation の逐条
#   - exit: 0=OK(close 可) / 1=INCOMPLETE(close 遮断) / 2=usage/schema error
# contexts: [E, C]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.9"
# ///
"""C10: triage 完了 close 前共有ゲート (spec-drift-guardian)。

C07 (issue close) / C06 (orchestrator) が close を許可する前に、対象 issue に紐づく
C01 triage-report と C03 triage-verdict を必須とし、影響の適用時は C02 sync-proposal と C04 sync-audit-verdict
と C11 provenance、実ファイルの post-image を独立に突合する決定論ゲート。

close (exit 0) を許可するのは以下を全て満たすときのみ:
  1. 指定された artifact が各 schema に妥当 (必須キー + enum。malformed は exit 2)。
  2. cross-artifact digest 整合:
     triage_verdict.diff_sha256 == triage_report.diff_sha256、
     sync_audit_verdict.proposal_sha256 == sync_proposal.proposal_sha256。
  3. triage_verdict.agree == true (独立 verifier が triage に同意)。
  4. sync_audit_verdict.verdict == "PASS" (proposer != approver)。
  5. 次のいずれかの close 経路:
     - applied_verified 経路: sync_proposal.status == "applied_verified" かつ
       approval.granted == true (issue 単位ゲート) かつ proposals[] の全要素が
       (post_image_sha256 非 null かつ --target-root/target_path の実ファイル
       sha256 == post_image_sha256 かつ validator_results が全 passed かつ
       target_path が allowlist 内)。→ status=applied_verified。
     - verified-no-change 経路: triage で impacted==true な軸が 0 件かつ
       agree == true (コード変更不要だが独立 verdict は必須)。
       → status=independently_verified_no_change。

上記以外 (proposal-only=status proposed / 未承認 / 未適用 / hash 不一致 /
validator fail / verdict FAIL / agree false) は INCOMPLETE (exit 1) とし、
拒否理由を reasons へ列挙する。fail-closed・stdlib only・network:false・write-scope:none。
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path, PurePosixPath

# --- schema enum 定数 (schemas/*.schema.json と一致) ---
ARTIFACT_KINDS = {"rubric", "schema", "template", "other"}
AXES = {"name", "type", "required", "enum", "semantics"}
FINDING_KINDS = {"missed", "false-positive", "mismatch"}
PROPOSAL_STATUS = {"proposed", "applied_verified"}
AUDIT_VERDICTS = {"PASS", "FAIL"}
PROPOSAL_CORE = ("target_path", "axis", "before", "after", "proposed_diff", "pre_image_sha256")
IMPACT_CORE = ("artifact_kind", "artifact_path", "axis", "before", "after", "impacted")

# --- allowlist glob (references/apply-gate-policy.md §1 と一致) ---
ALLOWLIST = [
    "plugins/harness-creator/**/rubric.json",
    "plugins/harness-creator/**/templates/**",
    "plugins/harness-creator/**/*.schema.json",
]


def normalize_target_path(path: str) -> str | None:
    """target_path を repo-root 相対の正規形へ直す。escape する path は None を返す。

    fnmatch は純字句照合で `*` が `/` を跨ぐため、正規化前に glob 照合すると
    `plugins/harness-creator/../../outside/rubric.json` のような `..` 列を allowlist が
    吸収して fail-open する (apply-gate-policy §1 が要求する「先頭 `./`・`..` を排除」の実装)。
    絶対 path・repo-root の外へ出る path は許可しない。
    """
    if not path or path.startswith("/") or PurePosixPath(path).is_absolute():
        return None
    parts: list[str] = []
    for seg in PurePosixPath(path).parts:
        if seg in ("", "."):
            continue
        if seg == "..":
            if not parts:
                return None  # repo-root より上へ出る
            parts.pop()
            continue
        parts.append(seg)
    return "/".join(parts) if parts else None


def in_allowlist(path: str) -> bool:
    """target_path が apply-gate allowlist glob のいずれかに一致するか (決定論照合)。

    照合前に repo-root 相対へ正規化する。正規化できない (escape する) path は不許可。
    """
    p = normalize_target_path(path)
    if p is None:
        return False
    return any(fnmatch.fnmatch(p, g) for g in ALLOWLIST)


def _is_bool(v: object) -> bool:
    return isinstance(v, bool)


def _is_int(v: object) -> bool:
    # JSON の boolean は int の派生なので明示的に除外する。
    return isinstance(v, int) and not isinstance(v, bool)


def _is_tracker_key(v: object) -> bool:
    """GitHub issue 番号または Beads issue id を受理する。"""
    return _is_int(v) or (isinstance(v, str) and bool(v.strip()))


def _require(d: object, keys: list[str], label: str, errors: list[str]) -> bool:
    """d が dict かつ全 required keys を持つか検査する。欠落は errors へ記録。"""
    if not isinstance(d, dict):
        errors.append(f"{label}: JSON オブジェクトでない")
        return False
    missing = [k for k in keys if k not in d]
    if missing:
        errors.append(f"{label}: 必須キー欠落: {', '.join(missing)}")
        return False
    return True


def _validate_impacts(items: object, label: str, errors: list[str]) -> None:
    """triage-report.impacts / triage-verdict.rederived_impacts の共通構造検査。"""
    if not isinstance(items, list):
        errors.append(f"{label}: 配列でない")
        return
    keys = ["artifact_kind", "artifact_path", "axis", "before", "after", "impacted", "evidence"]
    for i, it in enumerate(items):
        if not _require(it, keys, f"{label}[{i}]", errors):
            continue
        if it.get("artifact_kind") not in ARTIFACT_KINDS:
            errors.append(f"{label}[{i}].artifact_kind={it.get('artifact_kind')!r} が enum 外")
        if it.get("axis") not in AXES:
            errors.append(f"{label}[{i}].axis={it.get('axis')!r} が enum 外")
        if not isinstance(it["artifact_path"], str) or not it["artifact_path"]:
            errors.append(f"{label}[{i}].artifact_path が非空文字列でない")
        if not _is_bool(it.get("impacted")):
            errors.append(f"{label}[{i}].impacted が boolean でない")


def validate_triage_report(d: object, errors: list[str]) -> None:
    label = "triage-report"
    if not _require(d, ["issue", "base_commit", "source_commit", "diff_sha256", "complete", "impacts"], label, errors):
        return
    if not _is_tracker_key(d.get("issue")):
        errors.append(f"{label}.issue が GitHub issue 番号または Beads issue id でない")
    if d.get("complete") is not True:
        errors.append(f"{label}.complete が true でない (完全 diff 証明が無い)")
    if not isinstance(d.get("diff_sha256"), str):
        errors.append(f"{label}.diff_sha256 が文字列でない")
    _validate_impacts(d.get("impacts"), f"{label}.impacts", errors)


def validate_triage_verdict(d: object, errors: list[str]) -> None:
    label = "triage-verdict"
    if not _require(d, ["issue", "diff_sha256", "rederived_impacts", "agree", "findings", "verdict_sha256"], label, errors):
        return
    if not _is_tracker_key(d.get("issue")):
        errors.append(f"{label}.issue が GitHub issue 番号または Beads issue id でない")
    if not isinstance(d.get("diff_sha256"), str):
        errors.append(f"{label}.diff_sha256 が文字列でない")
    if not _is_bool(d.get("agree")):
        errors.append(f"{label}.agree が boolean でない")
    _validate_impacts(d.get("rederived_impacts"), f"{label}.rederived_impacts", errors)
    findings = d.get("findings")
    if not isinstance(findings, list):
        errors.append(f"{label}.findings が配列でない")
    else:
        for i, it in enumerate(findings):
            if not _require(it, ["kind", "axis", "artifact_path", "detail"], f"{label}.findings[{i}]", errors):
                continue
            if it.get("kind") not in FINDING_KINDS:
                errors.append(f"{label}.findings[{i}].kind={it.get('kind')!r} が enum 外")
            if it.get("axis") not in AXES:
                errors.append(f"{label}.findings[{i}].axis={it.get('axis')!r} が enum 外")


def validate_sync_proposal(d: object, errors: list[str]) -> None:
    """sync-proposal コンテナ形の妥当性検査。

    issue/proposal_sha256/status/approval は issue 単位のゲート、proposals[] は
    proposal 単位の適用証跡 (minItems 1)。
    """
    label = "sync-proposal"
    keys = ["issue", "proposal_sha256", "status", "approval", "proposals"]
    if not _require(d, keys, label, errors):
        return
    if not _is_tracker_key(d.get("issue")):
        errors.append(f"{label}.issue が GitHub issue 番号または Beads issue id でない")
    if not isinstance(d.get("proposal_sha256"), str):
        errors.append(f"{label}.proposal_sha256 が文字列でない")
    if d.get("status") not in PROPOSAL_STATUS:
        errors.append(f"{label}.status={d.get('status')!r} が enum 外 (proposed|applied_verified)")
    approval = d.get("approval")
    if not _require(approval, ["granted", "by", "evidence"], f"{label}.approval", errors):
        pass
    elif not _is_bool(approval.get("granted")):
        errors.append(f"{label}.approval.granted が boolean でない")
    proposals = d.get("proposals")
    if not isinstance(proposals, list) or len(proposals) < 1:
        errors.append(f"{label}.proposals が 1 件以上の配列でない")
        return
    p_keys = [
        "target_path", "axis", "before", "after",
        "proposed_diff", "pre_image_sha256", "post_image_sha256", "validator_results",
    ]
    for i, p in enumerate(proposals):
        plabel = f"{label}.proposals[{i}]"
        if not _require(p, p_keys, plabel, errors):
            continue
        if not (isinstance(p.get("target_path"), str) and p.get("target_path")):
            errors.append(f"{plabel}.target_path が非空文字列でない")
        if p.get("axis") not in AXES:
            errors.append(f"{plabel}.axis={p.get('axis')!r} が enum 外")
        diff = p.get("proposed_diff")
        if not isinstance(diff, str) or not diff.strip():
            errors.append(f"{plabel}.proposed_diff が非空文字列でない")
        # pre は「対象ファイル不在=新規作成提案」で null (apply-gate-policy §3)。
        # schema と同じ nullability をここでも強制し、null が C10 だけ素通りするのを防ぐ。
        pre = p.get("pre_image_sha256")
        if pre is not None and not isinstance(pre, str):
            errors.append(f"{plabel}.pre_image_sha256 が文字列/null でない")
        post = p.get("post_image_sha256")
        if post is not None and not isinstance(post, str):
            errors.append(f"{plabel}.post_image_sha256 が文字列/null でない")
        vr = p.get("validator_results")
        if not isinstance(vr, list):
            errors.append(f"{plabel}.validator_results が配列でない")
        else:
            for j, it in enumerate(vr):
                if not _require(it, ["validator", "exit_code", "passed"], f"{plabel}.validator_results[{j}]", errors):
                    continue
                if not _is_int(it.get("exit_code")):
                    errors.append(f"{plabel}.validator_results[{j}].exit_code が integer でない")
                if not _is_bool(it.get("passed")):
                    errors.append(f"{plabel}.validator_results[{j}].passed が boolean でない")


def validate_sync_audit_verdict(d: object, errors: list[str]) -> None:
    label = "sync-audit-verdict"
    keys = ["issue", "proposal_sha256", "audited_targets", "omissions", "excesses", "allowlist_violations", "verdict"]
    if not _require(d, keys, label, errors):
        return
    if not _is_tracker_key(d.get("issue")):
        errors.append(f"{label}.issue が GitHub issue 番号または Beads issue id でない")
    if not isinstance(d.get("proposal_sha256"), str):
        errors.append(f"{label}.proposal_sha256 が文字列でない")
    if d.get("verdict") not in AUDIT_VERDICTS:
        errors.append(f"{label}.verdict={d.get('verdict')!r} が enum 外 (PASS|FAIL)")
    targets = d.get("audited_targets")
    if not isinstance(targets, list) or len(targets) < 1:
        errors.append(f"{label}.audited_targets が 1 件以上の配列でない")
    else:
        for i, it in enumerate(targets):
            if not _require(it, ["target_path", "axis"], f"{label}.audited_targets[{i}]", errors):
                continue
            if not isinstance(it["target_path"], str) or not it["target_path"]:
                errors.append(f"{label}.audited_targets[{i}].target_path が非空文字列でない")
            if it.get("axis") not in AXES:
                errors.append(f"{label}.audited_targets[{i}].axis={it.get('axis')!r} が enum 外")
    for arr_key in ("omissions", "excesses", "allowlist_violations"):
        if not isinstance(d.get(arr_key), list):
            errors.append(f"{label}.{arr_key} が配列でない")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def triage_verdict_digest(verdict: dict) -> str:
    body = {key: value for key, value in verdict.items() if key != "verdict_sha256"}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def approval_errors(proposal: dict) -> list[str]:
    approval = proposal["approval"]
    if approval["granted"] is not True:
        return ["G2 sync_proposal.approval.granted が true でない (明示承認なし)"]
    if not all(isinstance(approval[key], str) and approval[key].strip() for key in ("by", "evidence")):
        return ["G2 approval.by / approval.evidence に非空文字列が必要 (承認の出所が不明)"]
    if approval.get("proposal_sha256") != proposal["proposal_sha256"]:
        return ["G2 承認の proposal_sha256 が現行の提案と不一致"]
    return []


def proposal_digest(proposal: dict) -> str:
    """apply-gate-policy §4 に従い、編集内容を含む不変フィールドを署名対象にする。"""
    digest = hashlib.sha256()
    rows = [{"issue": proposal["issue"]}]
    rows.extend(
        {key: item[key] for key in PROPOSAL_CORE}
        for item in sorted(proposal["proposals"], key=lambda item: item["target_path"])
    )
    for row in rows:
        digest.update(json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    return digest.hexdigest()


def audit_binding_errors(proposal: dict, audit: dict) -> list[str]:
    reasons = []
    if audit["verdict"] != "PASS":
        reasons.append(f"G1 sync_audit_verdict.verdict={audit['verdict']!r} が PASS でない")
    if audit["proposal_sha256"] != proposal["proposal_sha256"]:
        reasons.append("G1 sync_audit_verdict.proposal_sha256 が sync_proposal.proposal_sha256 と不一致 (別提案の監査)")
    if proposal_digest(proposal) != proposal["proposal_sha256"]:
        reasons.append("G1 sync_proposal.proposal_sha256 が提案本文の再計算値と不一致")
    proposed = Counter((row["target_path"], row["axis"]) for row in proposal["proposals"])
    audited = Counter((row["target_path"], row["axis"]) for row in audit["audited_targets"])
    if audited != proposed:
        reasons.append("G1 sync_audit_verdict.audited_targets が提案の対象パス・軸と不一致")
    if any(audit[key] for key in ("omissions", "excesses", "allowlist_violations")):
        reasons.append("G1 sync_audit_verdict に監査の指摘が残っている")
    return reasons


def resolve_target(root: Path, target: str) -> Path:
    relative = normalize_target_path(target)
    if relative is None or ".." in PurePosixPath(target).parts or not in_allowlist(relative):
        raise ValueError(f"target_path={target!r} が allowlist 外")
    path = root
    for part in relative.split("/"):
        path /= part
        if path.is_symlink():
            raise ValueError(f"target_path={target!r} がシンボリックリンクを含む: {path}")
    return path


def triage_binding_errors(report: dict, verdict: dict) -> list[str]:
    def impact_rows(impacts: list[dict]) -> Counter:
        return Counter(
            json.dumps({key: item[key] for key in IMPACT_CORE}, sort_keys=True)
            for item in impacts
        )

    reasons = []
    if triage_verdict_digest(verdict) != verdict["verdict_sha256"]:
        reasons.append("G5 triage_verdict.verdict_sha256 が独立判定本文の再計算値と不一致")
    if verdict["findings"] or impact_rows(report["impacts"]) != impact_rows(verdict["rederived_impacts"]):
        reasons.append("G5 triage_report.impacts が独立検証の影響内容と不一致")
    return reasons


def proposal_impact_errors(proposal: dict, verdict: dict) -> list[str]:
    approved_changes = {
        (item["artifact_path"], item["axis"]): (item["before"], item["after"])
        for item in verdict["rederived_impacts"] if item["impacted"]
    }
    proposed_changes = {
        (item["target_path"], item["axis"]): (item["before"], item["after"])
        for item in proposal["proposals"]
    }
    if proposed_changes != approved_changes or len(proposed_changes) != len(proposal["proposals"]):
        return ["G5 提案の対象・軸・変更値が独立検証で確定した影響と不一致"]
    return []


def evaluate_pre_apply(
    issue: int | str,
    proposal: dict,
    audit: dict,
    target_root: Path,
    verdict: dict,
    report: dict,
) -> tuple[str, str, list[str]]:
    """apply 直前ゲート (apply-gate-policy §2 の G1-G5) を判定する。

    close ゲート (evaluate) は適用**後**の post-image を突合するため、構造上 pre-image
    drift を検出できない (適用後の実ファイルは post-image になっている)。G4「適用直前に
    実ファイル sha256 を再計算し pre_image_sha256 と一致」を LLM 手順だけに委ねると、
    見落とし時に drift したまま適用されるため、ここで機械検証する。
    agree も同様: 独立 verifier (C03) が triage の見逃し/誤検出を指摘したまま (agree=false)
    apply すると、誤った triage に基づく変更が入る。close で初めて弾くのでは手遅れなので
    apply 前に止める (apply-gate-policy §2 の IN1 追加条件)。
    全条件は AND。1 つでも欠けたら部分適用せず issue 全体を停止する (result != "OK")。
    """
    reasons: list[str] = []

    # IN1 追加条件: 独立 verifier が triage に同意していること。
    # agree=true は「特定の diff についての同意」であり、主語を束縛せず flag だけ見ると、
    # C01 を再実行して triage-report が変わったのに C03 を再実行していない場合に旧 verdict の
    # agree=true が流用され、誤 triage に基づく Edit が着弾する。close 経路と同じく
    # diff_sha256 一致を強制して「どの diff への同意か」を固定する。
    if verdict.get("agree") is not True:
        reasons.append("triage_verdict.agree が true でない (独立 verifier が triage に不同意のまま apply 不可)")
    if verdict.get("diff_sha256") != report.get("diff_sha256"):
        reasons.append(
            "triage_verdict.diff_sha256 が triage_report.diff_sha256 と不一致 "
            "(別 diff への agree を流用不可・C01 再実行後は C03 も再実行する)"
        )
    reasons.extend(triage_binding_errors(report, verdict))
    reasons.extend(proposal_impact_errors(proposal, verdict))
    for name, art in (("triage_report", report), ("triage_verdict", verdict)):
        if art.get("issue") != issue:
            reasons.append(f"{name}.issue={art.get('issue')!r} が --issue={issue} と不一致")

    reasons.extend(audit_binding_errors(proposal, audit))
    for name, art in (("sync_proposal", proposal), ("sync_audit_verdict", audit)):
        if art.get("issue") != issue:
            reasons.append(f"{name}.issue={art.get('issue')!r} が --issue={issue} と不一致")

    if proposal["status"] != "proposed":
        reasons.append("適用前の sync_proposal.status は proposed が必要")
    reasons.extend(approval_errors(proposal))

    for idx, p in enumerate(proposal.get("proposals") or []):
        p = p if isinstance(p, dict) else {}
        target_rel = str(p.get("target_path") or "")
        try:
            actual_file = resolve_target(target_root, target_rel)
        except (ValueError, OSError) as exc:
            reasons.append(f"G3 sync_proposal.proposals[{idx}]: {exc}")
            continue
        # G4: pre-image 一致。null は「対象ファイル不在=新規作成提案」を表す。
        pre = p.get("pre_image_sha256")
        if pre is None:
            if actual_file.exists():
                reasons.append(
                    f"G4 sync_proposal.proposals[{idx}] pre_image_sha256=null (新規作成提案) だが対象ファイルが実在する: {actual_file}"
                )
        elif not actual_file.is_file():
            reasons.append(
                f"G4 sync_proposal.proposals[{idx}] pre-image 対象ファイルが存在しない: {actual_file}"
            )
        else:
            actual = sha256_file(actual_file)
            if actual != pre:
                reasons.append(
                    f"G4 sync_proposal.proposals[{idx}] 実ファイル pre-image sha256 が pre_image_sha256 と不一致 (hash drift): actual={actual} expected={pre}"
                )

    if reasons:
        return "BLOCKED", reasons[0], reasons
    return "OK", "apply_allowed", []


def evaluate(
    issue: int | str,
    report: dict,
    verdict: dict,
    proposal: dict | None,
    audit: dict | None,
    target_root: Path,
) -> tuple[str, str, list[str]]:
    """close 判定を行い (result, status, reasons) を返す。

    result="OK" のとき status は close 経路名。"INCOMPLETE" のとき status は primary 拒否理由。
    """
    global_reasons: list[str] = []

    # 2. cross-artifact digest 整合。
    if verdict.get("diff_sha256") != report.get("diff_sha256"):
        global_reasons.append("triage_verdict.diff_sha256 が triage_report.diff_sha256 と不一致 (別 diff の検証)")
    global_reasons.extend(triage_binding_errors(report, verdict))
    for name, art in (("triage_report", report), ("triage_verdict", verdict)):
        if art.get("issue") != issue:
            global_reasons.append(f"{name}.issue={art.get('issue')!r} が --issue={issue} と不一致")

    # 3. 独立 verifier が triage に同意。
    agree = verdict.get("agree")
    if agree is not True:
        global_reasons.append("triage_verdict.agree が true でない (独立 verifier が triage に不同意)")

    # 影響なしは C01 と C03 の一致が証跡。適用のための提案や監査は生成しない。
    has_impact = any(item["impacted"] for item in report["impacts"])
    if not has_impact and not global_reasons:
        return "OK", "independently_verified_no_change", []
    if not has_impact:
        return "INCOMPLETE", global_reasons[0], global_reasons

    if proposal is None or audit is None:
        global_reasons.append("影響ありの close には sync-proposal と sync-audit-verdict が必要")
        return "INCOMPLETE", global_reasons[0], global_reasons

    global_reasons.extend(audit_binding_errors(proposal, audit))
    for name, art in (("sync_proposal", proposal), ("sync_audit_verdict", audit)):
        if art.get("issue") != issue:
            global_reasons.append(f"{name}.issue={art.get('issue')!r} が --issue={issue} と不一致")

    # --- applied_verified 経路 (issue 単位ゲート + 全 proposal の適用証跡) ---
    applied_reasons = proposal_impact_errors(proposal, verdict)
    status_val = proposal.get("status")
    if status_val != "applied_verified":
        applied_reasons.append(f"sync_proposal.status={status_val!r} が applied_verified でない (proposal-only は close 不可)")
    applied_reasons.extend(approval_errors(proposal))
    # proposals[] を走査し、全要素が適用証跡を満たすことを要求する。
    proposals = proposal.get("proposals") or []
    for idx, p in enumerate(proposals):
        p = p if isinstance(p, dict) else {}
        target_rel = str(p.get("target_path") or "")
        try:
            actual_file = resolve_target(target_root, target_rel)
        except (ValueError, OSError) as exc:
            applied_reasons.append(f"sync_proposal.proposals[{idx}]: {exc}")
            continue
        post = p.get("post_image_sha256")
        if not post:
            applied_reasons.append(f"sync_proposal.proposals[{idx}].post_image_sha256 が null/空 (未適用)")
        elif not actual_file.is_file():
            applied_reasons.append(f"sync_proposal.proposals[{idx}] post-image 対象ファイルが存在しない: {actual_file}")
        else:
            actual = sha256_file(actual_file)
            if actual != post:
                applied_reasons.append(
                    f"sync_proposal.proposals[{idx}] 実ファイル post-image sha256 が post_image_sha256 と不一致 (drift): actual={actual} expected={post}"
                )
        vr = p.get("validator_results") or []
        if not vr:
            applied_reasons.append(f"sync_proposal.proposals[{idx}].validator_results が空 (適用後 validator 未実行)")
        else:
            failed = [
                v["validator"] for v in vr
                if v["passed"] is not True or v["exit_code"] != 0
            ]
            if failed:
                applied_reasons.append(f"sync_proposal.proposals[{idx}].validator_results に fail あり: {failed}")
    reasons = global_reasons + applied_reasons
    if reasons:
        return "INCOMPLETE", reasons[0], reasons
    return "OK", "applied_verified", []


def _load_json(path: Path, label: str, errors: list[str]):
    if not path.is_file():
        errors.append(f"{label} が見つからない: {path}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        errors.append(f"{label} の JSON parse error: {exc}")
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="C10 close 前共有ゲート: C01 と C03 を突合し、影響の適用時は提案・監査と実 post-image も確認する",
    )
    ap.add_argument(
        "--issue", required=True,
        help="対象 tracker key (GitHub issue 番号または Beads issue id)",
    )
    ap.add_argument(
        "--mode", choices=("close", "pre-apply"), default="close",
        help="close (既定): C01・C03 の一致を必須とし、影響がある場合は提案・監査と実 post-image も照合 / "
             "pre-apply: apply 直前に G1-G5 (監査 PASS・承認・allowlist・pre-image 一致・C03 agree + diff_sha256 束縛) を判定",
    )
    ap.add_argument("--triage-report", required=True, help="C01 triage-report.json")
    ap.add_argument("--triage-verdict", required=True,
                    help="C03 triage-verdict.json (両 mode で必須。pre-apply では agree と diff_sha256 束縛を検証する)")
    ap.add_argument("--sync-proposal", help="C02 sync-proposal.json (影響の適用時は必須)")
    ap.add_argument("--sync-audit-verdict", help="C04 sync-audit-verdict.json (影響の適用時は必須)")
    ap.add_argument("--target-root", required=True, help="pre/post-image 実ファイルを解決する repo-root ディレクトリ")
    args = ap.parse_args(argv)

    # --- 入力ロード (usage error → exit 2) ---
    load_errors: list[str] = []
    has_sync_inputs = bool(args.sync_proposal and args.sync_audit_verdict)
    partial_sync_inputs = bool(args.sync_proposal or args.sync_audit_verdict) and not has_sync_inputs
    if partial_sync_inputs or (args.mode == "pre-apply" and not has_sync_inputs):
        load_errors.append("--sync-proposal と --sync-audit-verdict は両方を指定する")
    proposal = _load_json(Path(args.sync_proposal), "sync-proposal", load_errors) if has_sync_inputs else None
    audit = _load_json(Path(args.sync_audit_verdict), "sync-audit-verdict", load_errors) if has_sync_inputs else None
    verdict = _load_json(Path(args.triage_verdict), "triage-verdict", load_errors)
    report = _load_json(Path(args.triage_report), "triage-report", load_errors)
    if load_errors:
        for e in load_errors:
            sys.stderr.write(e + "\n")
        _emit(sys.stdout, "ERROR", load_errors[0], load_errors)
        return 2

    # --- schema 妥当性 (malformed → exit 2) ---
    schema_errors: list[str] = []
    if has_sync_inputs:
        validate_sync_proposal(proposal, schema_errors)
        validate_sync_audit_verdict(audit, schema_errors)
    validate_triage_verdict(verdict, schema_errors)
    validate_triage_report(report, schema_errors)
    if schema_errors:
        for e in schema_errors:
            sys.stderr.write(e + "\n")
        _emit(sys.stdout, "ERROR", "schema error", schema_errors)
        return 2

    # 後方互換: 数字のみの key は従来通り JSON integer と照合する。
    issue_key: int | str = int(args.issue) if args.issue.isdigit() else args.issue

    if args.mode == "pre-apply":
        result, status, reasons = evaluate_pre_apply(
            issue_key, proposal, audit, Path(args.target_root), verdict, report
        )
        _emit(sys.stdout, result, status, reasons)
        if result != "OK":
            for r in reasons:
                sys.stderr.write(r + "\n")
            return 1
        return 0

    # --- close 判定 ---
    result, status, reasons = evaluate(
        issue_key, report, verdict, proposal, audit, Path(args.target_root)
    )
    _emit(sys.stdout, result, status, reasons)
    if result != "OK":
        for r in reasons:
            sys.stderr.write(r + "\n")
        return 1
    return 0


def _emit(stream, result: str, status: str, reasons: list[str]) -> None:
    stream.write(
        json.dumps({"result": result, "status": status, "reasons": reasons}, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    raise SystemExit(main())
