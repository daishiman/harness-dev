#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: decide-mode
# purpose: 公開済みであることを検証し、引き渡し先の mode を決める
# inputs: --kickoff、--purpose、--options、--summary、--out と出力先にある公開の証跡
# outputs: next-action.json または停止理由
# contexts: [C, E]
# network: false
# write-scope: --out のファイル
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""kickoff/purpose/options/summary から mode を機械判定。LLM は呼ばない。

precondition gate (逸脱B封鎖): skill 生成 (run-build-skill) へ進む handoff を確定する前に、
Notion 公開完了を必須前提として検証する。`output/<hint>/notion-publish-result.json` が存在し、
かつ `notion-log.json.status == "published"` でなければ exit 2 で停止し、未公開のまま skill
生成へ横流れさせない。CI / dry-run 用に `--allow-skip` と環境変数
`INTAKE_ALLOW_SKIP_PUBLISH_GATE=1` の両方があるときだけ gate を緩和する。

exit: 0=next-action.json を書いた / 2=precondition gate で停止 / 3=入力の欠落・parse 不能、
または kickoff.pattern が A-E・P のどれでもない。
split_candidates は常に [] を返す。分割案の列挙と D→E の格下げは呼び出し側 LLM の後処理で、
最終形は validate-next-action.py が検査する。
"""
import argparse, json, os, sys
from pathlib import Path
import hashlib


PUBLISH_RESULT_NAME = "notion-publish-result.json"
NOTION_LOG_NAME = "notion-log.json"
INTAKE_JSON_NAME = "intake.json"


sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from notion_config import canonical_notion_id as _shared_notion_id


def canonical_notion_id(value):
    if not isinstance(value, str):
        return ""
    try:
        return _shared_notion_id(value) or ""
    except ValueError:
        return ""


def load_json_object(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("JSON object が必要")
    return data


def check_publish_digest(intake_sha256: str, result: dict, log: dict, hint: str):
    """公開の証跡が今の intake.json を公開したものかを SHA-256 で確かめる。返り値: (ok, reason)。

    - notion-log.json の intake_sha256 (この公開が表す intake.json の SHA-256) が今の intake.json と一致する。
    - notion-publish-result.json と notion-log.json の published_input_sha256 (送った bytes の SHA-256) が
      空でなく一致する (同じ公開の記録である)。
    digest を持たない過去の証跡は既定で止める (fail-closed)。警告で通すと、古い公開の証跡と
    その後に変わった intake.json を取り違えたまま skill 生成へ進みうる。止めたときの戻り方は
    同じページへの公開し直し (update なので page_id は変わらず、何度でも同じ結果になる) で、
    データを壊さない。"""
    republish = f"/intake-publish {hint} で同じページへ公開し直す"
    log_digest = log.get("intake_sha256")
    log_input = log.get("published_input_sha256")
    result_input = result.get("published_input_sha256")
    if not all(isinstance(v, str) and v for v in (log_digest, log_input, result_input)):
        return False, (
            "公開の証跡に intake.json の SHA-256 が無い (digest を記録する前の公開)。"
            f"公開した内容が今の intake.json と同じかを確かめられないので、{republish}"
        )
    if log_input != result_input:
        return False, (
            "notion-publish-result.json と notion-log.json の published_input_sha256 が一致しない "
            f"(別の公開の記録)。{republish}"
        )
    if log_digest != intake_sha256:
        return False, (
            f"公開後に intake.json が変わった (notion-log.json.intake_sha256={log_digest}, "
            f"今の intake.json={intake_sha256})。{republish}。改訂の途中なら run-intake-revise の昇格を終える"
        )
    return True, ""


def check_publish_precondition(out_path: Path):
    """skill 生成へ進む前提として Notion 公開完了を検証。
    返り値: (ok: bool, reason: str)。out_path の親 (= output/<hint>/) を SSOT 位置とみなす。

    intake.json が必要で、notion-log.json の intake_sha256 がその SHA-256 と一致しなければ公開済みと
    みなさない (check_publish_digest)。"""
    out_dir = out_path.resolve().parent
    result_path = out_dir / PUBLISH_RESULT_NAME
    log_path = out_dir / NOTION_LOG_NAME
    if not result_path.exists():
        return False, f"{result_path} が存在しない (Notion 未公開のまま skill 生成へ進めない)"
    if not log_path.exists():
        return False, f"{log_path} が存在しない (publish ログ未生成)"
    try:
        log = load_json_object(log_path)
    except (OSError, ValueError) as e:
        return False, f"{log_path} 読込失敗: {e}"
    status = log.get("status")
    if status != "published":
        return False, f"notion-log.json.status={status!r} (期待: 'published')"
    try:
        result = load_json_object(result_path)
    except (OSError, ValueError) as e:
        return False, f"{result_path} 読込失敗: {e}"
    if not (result.get("page_id") or result.get("id")):
        return False, f"{result_path} に page_id が無い (公開未確定)"
    result_page_id = canonical_notion_id(result.get("page_id") or result.get("id"))
    if not result_page_id:
        return False, f"{result_path} の page_id が不正"
    log_page_id = log.get("page_id")
    if "page_id" in log and canonical_notion_id(log_page_id) != result_page_id:
        return False, "notion-log.json.page_id と notion-publish-result.json.page_id が一致しない"
    intake_path = out_dir / INTAKE_JSON_NAME
    if not intake_path.exists():
        return False, f"{intake_path} が存在しない (公開した内容と照合する intake.json が無い)"
    try:
        # 照合する SHA-256 と中身を同じ bytes から作る。
        intake_bytes = intake_path.read_bytes()
        intake = json.loads(intake_bytes.decode("utf-8"))
        if not isinstance(intake, dict):
            raise ValueError("JSON object が必要")
    except (OSError, ValueError) as e:
        return False, f"{intake_path} 読込失敗: {e}"
    target = intake.get("notion_target")
    if target is not None and not isinstance(target, dict):
        return False, "intake.json.notion_target が JSON object でない"
    target = target or {}
    target_id = target.get("page_id") or target.get("page_url")
    target_page_id = canonical_notion_id(target_id)
    if target_id and target_page_id != result_page_id:
        return False, (
            "notion_target.page_id と publish result page_id が一致しない "
            f"(target={target_page_id}, result={result_page_id})"
        )
    ok, reason = check_publish_digest(hashlib.sha256(intake_bytes).hexdigest(), result, log, out_dir.name)
    if not ok:
        return False, reason
    return True, "Notion 公開完了を確認 (status=published, page_id 有り, target 一致, intake.json の SHA-256 一致)"


NON_SKILL_COMPONENT_KINDS = {"hook", "command", "slash-command", "agent", "sub-agent", "mcp"}


def detect_plugin_scale(kick, opts, summ):
    """mode P (plugin 規模構想) の決定論判定。正本: references/mode-catalog.md「mode P 判定条件」。
    返り値: (is_p: bool, reason: str)。既存 A-E 判定より先に評価する。"""
    for label, src in (("summary", summ), ("options", opts), ("kickoff", kick)):
        if isinstance(src, dict) and src.get("plugin_scale") is True:
            return True, f"{label}.plugin_scale=true の明示宣言 (mode-catalog P 行: plugin 規模構想)"
    requests = []
    for src in (summ, opts):
        if isinstance(src, dict) and isinstance(src.get("component_requests"), list):
            requests.extend(str(x).strip().lower() for x in src["component_requests"])
    non_skill = sorted({r for r in requests if r in NON_SKILL_COMPONENT_KINDS})
    if non_skill:
        return True, (
            f"component_requests に非 skill コンポーネント {non_skill} の要望 "
            "(mode-catalog P 行: 複数コンポーネント/hook/command 要望)"
        )
    skill_like = [r for r in requests if r not in NON_SKILL_COMPONENT_KINDS]
    if len(skill_like) >= 2:
        return True, (
            f"component_requests に skill 系要素が {len(skill_like)} 件 "
            "(mode-catalog P 行: 複数 skill 分解が濃厚)"
        )
    return False, ""


# mode-catalog.md の右列は受け手との互換値。現行の run-build-skill のモード名は同じ文書の引き渡し先を参照。
HANDOFF_PHASE = {
    "A": "Step 1 (elicit)",
    "B": "Step 1 (elicit --mode update)",
    "C": "Step 1 (elicit --mode update, prompt-only)",
    "D": "Step 1 (elicit, split first)",
    "E": "P1-kickoff (re-intake)",
    "P": "R1 (elicit-goal)",
}


def load_json_required(path: str, label: str):
    p = Path(path)
    if not p.exists():
        sys.stderr.write(f"[decide-mode] input missing: {label}={p}\n")
        sys.exit(3)
    try:
        return load_json_object(p)
    except (OSError, ValueError) as e:
        sys.stderr.write(f"[decide-mode] input invalid: {label}={p}: {e}\n")
        sys.exit(3)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kickoff", required=True)
    p.add_argument("--purpose", required=True)
    p.add_argument("--options", required=True)
    p.add_argument("--summary", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--allow-skip", action="store_true",
                   help="CI/dry-run 用: Notion 公開 precondition gate を緩和 (本番では使わない)")
    a = p.parse_args()

    # precondition gate: Notion 公開完了が skill 生成の必須前提 (逸脱B封鎖)。
    ok, reason = check_publish_precondition(Path(a.out))
    if not ok:
        if a.allow_skip:
            if os.environ.get("INTAKE_ALLOW_SKIP_PUBLISH_GATE") != "1":
                sys.stderr.write(
                    "[decide-mode] BLOCK: --allow-skip requires INTAKE_ALLOW_SKIP_PUBLISH_GATE=1 "
                    "(CI/dry-run 以外での迂回を禁止)。\n"
                )
                sys.exit(2)
            sys.stderr.write(
                f"[decide-mode] WARN: publish precondition 未充足だが --allow-skip により続行: {reason}\n"
            )
        else:
            sys.stderr.write(
                f"[decide-mode] BLOCK: Notion 公開完了が skill 生成の必須前提です。{reason}\n"
                f"  先に intake_publish_pipeline.py で Notion 公開を完了させてください。\n"
                f"  (CI/dry-run のみ --allow-skip で緩和可)\n"
            )
            sys.exit(2)
    kick = load_json_required(a.kickoff, "kickoff")
    purp = load_json_required(a.purpose, "purpose")
    _opts = load_json_required(a.options, "options")
    summ = load_json_required(a.summary, "summary")
    purpose = purp.get("true_purpose", {})
    verb = purpose.get("verb_object", "") if isinstance(purpose, dict) else None
    if not isinstance(verb, str):
        sys.stderr.write("[decide-mode] input invalid: true_purpose.verb_object が文字列でない\n")
        sys.exit(3)
    # 簡易判定: plugin 規模徴候 (mode P) を最優先で評価し、無ければ Phase 1 の暫定 pattern を
    # 尊重しつつ、verb 空・分裂検知時のみ E/D に格下げ。
    init = kick.get("pattern", "E")
    if not isinstance(init, str) or init not in HANDOFF_PHASE:
        sys.stderr.write(f"[decide-mode] input invalid: kickoff.pattern={init!r} (A-E・P のどれでもない)\n")
        sys.exit(3)
    mode = init
    reason = f"kickoff.pattern={init} を採用"
    multi = False
    splits = []
    is_p, p_reason = detect_plugin_scale(kick, _opts, summ)
    if is_p:
        mode = "P"
        multi = True
        reason = p_reason
    elif not verb.strip():
        mode = "E"
        reason = "true_purpose.verb_object が空のため判定不能"
    elif " と " in verb or "+" in verb:
        mode = "D"
        multi = True
        reason = "verb_object に複数責務の徴候 (連結語) あり"
    out = {
        "mode": mode,
        "reason": reason,
        "multi_skill_suspicion": multi,
        "split_candidates": splits,
        "confirmed_with_user": False,
        "handoff_target": "plugin-dev-planner" if mode == "P" else "harness-creator",
        "harness_creator_handoff_phase": HANDOFF_PHASE[mode],
    }
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"mode={mode}")


if __name__ == "__main__":
    main()
