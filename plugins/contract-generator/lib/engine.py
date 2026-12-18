#!/usr/bin/env python3
# /// script
# name: engine
# purpose: 契約書量産の共有エンジン。--phase{draft,poll,finalize,legacy,all}でステータスマシンを駆動。各スキルから呼ばれる。
# inputs:
#   - argv: --type --phase --row --config --dry-run --allow-drift --strict
# outputs:
#   - Google Docs/PDF 生成 + Slack通知/承認検知 + 台帳書き戻し + 完了レポート
# contexts: [C, E]
# network: true
# write-scope: google-drive,google-sheets
# dependencies: []
# requires-python: ">=3.11"
# ///
"""責務: オーケストレータ CLI(標準ライブラリのみ・pip不要。全責務を束ねる)。

フロー: config+auth → ensure-schema → 対象行抽出 → (validate) → docx差込 →
drift検知 → Google Docs版(黄色維持)+PDF版(黄色除去)保存 → 台帳書き戻し → レポート。

phase ハンドラは PHASE_HANDLERS dispatcher で分離(draft/poll/finalize/legacy)。
legacy は後方互換の1パス即時生成(Docs+PDF)。phase 未指定時は legacy フォールバック+
DeprecationWarning を stderr へ出す。
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime

# 同じ lib/ 内モジュールを、起動方法(任意 cwd・絶対パス起動・-m 等)に依存せず import できるよう
# 自身のディレクトリを sys.path 先頭へ明示追加する。導入後ユーザーがどこから起動しても堅牢。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import appendix  # noqa: E402
import config_auth  # noqa: E402
import docx_fill  # noqa: E402
from keychain_get_secret import KeychainError  # noqa: E402
import ledger  # noqa: E402
import render  # noqa: E402
import validate  # noqa: E402

TYPES = {"individual": "個人", "corporate": "法人"}


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _filename(row, title):
    no = (row.get("No", "") or str(row.get("_row_number", ""))).strip()
    name = (row.get("乙氏名・名称") or row.get("乙法人名・名称") or "乙").strip()
    ymd = datetime.now().strftime("%Y%m%d")
    safe = name.replace("/", "_").replace(" ", "")
    return f"{no}_{safe}_業務委託契約書_{ymd}"


def _ledger_url(cfg, title):
    return f"https://docs.google.com/spreadsheets/d/{cfg['spreadsheet_id']}/edit (シート:{title})"


def _slack_ts(row):
    return (row.get("Slack_メッセージTS（自動）") or row.get("Slack_メッセージTS") or "").strip()


def _prepare_validation(ctx, row):
    """validate + 必須欠損検査の共通前処理。続行可なら (type_map, warnings, None) を返し、
    中断結果があれば (type_map, warnings, result_dict) を返す。"""
    type_map = ctx["mapping"][ctx["t_key"]]
    label = row.get("乙氏名・名称") or row.get("乙法人名・名称") or f"row{row['_row_number']}"
    errors, warnings = validate.validate_row(row, type_map)
    warnings = list(warnings)
    if ctx["t_key"] == "corporate":
        warnings.extend(appendix.appendix_warnings(row))
    missing = validate.required_missing_columns(row, type_map)
    if missing:
        msg = f"[SKIP] {label}: 必須列が空 {missing} → AskUserQuestion で補完が必要"
        if ctx["strict"]:
            raise SystemExit(msg)
        return type_map, warnings, {"row": row["_row_number"], "status": "needs-input",
                                    "missing": missing, "note": msg}
    if errors:
        return type_map, warnings, {"row": row["_row_number"], "status": "invalid", "errors": errors}
    return type_map, warnings, None


def _fill_documents(ctx, row, type_map):
    """テンプレ取得+差込。drift があれば結果を返す。OKなら (base, out_yellow, out_clean,
    drift, appendices, None) を返す。"""
    tpl = render.fetch_template(ctx["token"], ctx["cfg"]["templates_folder_id"],
                                type_map["template_name_pattern"])
    tpl_dir = os.path.dirname(tpl)
    try:
        base = _filename(row, ctx["title"])
        out_yellow = os.path.join(tempfile.gettempdir(), base + "_黄色.docx")
        out_clean = os.path.join(tempfile.gettempdir(), base + ".docx")
        post_fill = None
        appendices = []
        if ctx["t_key"] == "corporate" and appendix.needs_appendix(row):
            def post_fill(doc, _row=row, _made=appendices):
                _made.extend(appendix.append_appendices(doc, _row))
        drift, _, _ = docx_fill.fill_to_files(tpl, type_map, row, ctx["mapping"],
                                              out_yellow, out_clean, post_fill)
    finally:
        shutil.rmtree(tpl_dir, ignore_errors=True)
    if drift["leftover_markers"] and not ctx["allow_drift"]:
        return base, out_yellow, out_clean, drift, appendices, {
            "row": row["_row_number"], "status": "drift", "drift": drift,
            "note": "未置換プレースホルダ残存。scan_template.py で診断し template-mapping.json/台帳を更新。",
        }
    return base, out_yellow, out_clean, drift, appendices, None


def _handle_poll(ctx, row):
    """poll: 差込せず Slack 承認検知のみ。"""
    import slack_poll
    ts = _slack_ts(row)
    if not ts:
        return {"row": row["_row_number"], "status": "no-ts",
                "note": "Slack_メッセージTS未記録(先にdraft)"}
    approved, approver = slack_poll.check_approved(ctx["cfg"], ts)
    if approved and not ctx["dry_run"]:
        now = _now()
        ledger.writeback(ctx["token"], ctx["cfg"]["spreadsheet_id"], ctx["title"],
                         row["_row_number"],
                         {"ステータス": "approved", "承認者": approver or "",
                          "承認日時": now, "更新日時": now}, ctx["dry_run"])
    return {"row": row["_row_number"], "status": "approved" if approved else "waiting",
            "approver": approver}


def _handle_draft(ctx, row):
    """draft: Docs 黄色版のみ生成 + Slack通知 + 台帳 draft 書込。"""
    type_map, warnings, halt = _prepare_validation(ctx, row)
    if halt:
        return halt
    base, out_yellow, out_clean, drift, appendices, halt = _fill_documents(ctx, row, type_map)
    if halt:
        for p in (out_yellow, out_clean):
            try: os.unlink(p)
            except OSError: pass
        return halt
    if ctx["dry_run"]:
        for p in (out_yellow, out_clean):
            try: os.unlink(p)
            except OSError: pass
        return {"row": row["_row_number"], "status": "dry-run", "file": base,
                "drift": drift, "warnings": warnings, "appendices": appendices, "phase": "draft"}
    import slack_notify
    folder = ctx["cfg"][type_map["output_folder_key"]]
    ts = _now()
    try:
        doc_id, doc_url = render.upload_as_gdoc(ctx["token"], out_yellow, base, folder)
    finally:
        for p in (out_yellow, out_clean):
            try: os.unlink(p)
            except OSError: pass
    msg = slack_notify.build_draft_message(row, ctx["title"], doc_url,
                                           _ledger_url(ctx["cfg"], ctx["title"]),
                                           row.get("No", ""))
    slack_ts = slack_notify.post(ctx["cfg"], msg, dry_run=ctx["dry_run"])
    updates = {
        "ファイル名": base + ".docx", "契約書URL": doc_url, "ステータス": "draft",
        "冪等キー": ledger.idempotency_key(row),
        "Slack_メッセージTS": slack_ts or "", "Slack_通知日時": ts,
        "作成日時": row.get("作成日時（自動記入）") or ts, "更新日時": ts,
    }
    if appendices:
        updates["別紙URL"] = doc_url
    ledger.writeback(ctx["token"], ctx["cfg"]["spreadsheet_id"], ctx["title"],
                     row["_row_number"], updates, ctx["dry_run"])
    return {"row": row["_row_number"], "status": "draft", "file": base,
            "doc_url": doc_url, "slack_ts": slack_ts, "warnings": warnings,
            "appendices": appendices}


def _draft_document(row):
    draft_url = row.get("契約書URL（自動・Docs黄色版）") or row.get("契約書URL（自動記入）") or ""
    match = re.fullmatch(r"https://docs\.google\.com/document/d/([A-Za-z0-9_-]+)(?:/[^\s]*)?", draft_url)
    return (draft_url, match[1] if match else None)


def _handle_finalize(ctx, row):
    """確認済みの下書きの版から黄色のみを除き、確定の証跡を台帳へ記録する。"""
    type_map = ctx["mapping"][ctx["t_key"]]
    number = row["_row_number"]
    folder = ctx["cfg"][type_map["output_folder_key"]]
    if (row.get("ステータス") or "").strip() == "completed":
        return _completed_finalization(ctx, row, folder)
    if ctx.get("cleanup_completed"):
        return {"row": number, "status": "needs-input", "note": "予約の掃除は台帳が completed の行に限ります"}
    draft_url, draft_id = _draft_document(row)
    thread_ts = _slack_ts(row)
    if not draft_id or not thread_ts or not ctx["cfg"].get("slack_channel"):
        return {"row": number, "status": "needs-input", "note": "下書き Docs と通知先スレッドの確認が必要です"}
    version = render.draft_version(ctx["token"], draft_id)
    scope = {
        "spreadsheet": ctx["cfg"]["spreadsheet_id"], "sheet": ctx["title"], "row": number,
        "contract_number": row.get("No", ""), "record_key": ledger.idempotency_key(row),
        "draft_id": draft_id, "draft_version": version, "folder": folder,
        "slack_channel": ctx["cfg"]["slack_channel"], "thread_ts": thread_ts,
    }
    approval_sha256 = hashlib.sha256(json.dumps(scope, sort_keys=True).encode("utf-8")).hexdigest()
    if ctx["dry_run"]:
        return {"row": number, "status": "dry-run", "draft_url": draft_url, "draft_version": version,
                "approval_sha256": approval_sha256}
    if approval_sha256 != ctx["approval_sha256"]:
        return {"row": number, "status": "stale-preview", "note": "対象行・文書版・共有先を再確認してください"}
    def release(row_filter):
        AfterSharing(ctx, row_filter, scope).release_lock()

    with ledger.bind_finalization(
        ctx["token"], scope["spreadsheet"], ctx["title"], number, draft_id, approval_sha256, release,
    ) as row_filter:
        return _publish_approved_draft(ctx, row, row_filter, scope, approval_sha256)


def _completed_finalization(ctx, row, folder):
    number = row["_row_number"]
    pdf_url = row.get("PDF_URL（自動・黄色除去版）") or row.get("PDF_URL（自動記入）") or row.get("PDF_URL") or ""
    match = re.fullmatch(r"https://drive\.google\.com/file/d/([A-Za-z0-9_-]+)/view(?:[?#][^\s]*)?", pdf_url)
    if match:
        approval = ctx.get("approval_sha256")
        try:
            properties = render.finalized_pdf_properties(ctx["token"], match[1], folder)
        except ValueError:
            properties = None
        if properties is not None:
            stored = properties.get("contractFinalization")
            # 前の実行が台帳を completed にした後 (予約の掃除の前) で止まっていても、sent の PDF に
            # 残した共有の根拠をこの結果へ戻す。sent でない PDF からは何も足さない。
            result = {"row": number, "status": "completed", "pdf_url": pdf_url,
                      **_share_evidence(match[1], properties)}
            valid_approval = isinstance(stored, str) and re.fullmatch(r"[0-9a-f]{64}", stored)
            if "contractShare" not in properties and (
                stored is None or (valid_approval and (ctx["dry_run"] or ctx.get("cleanup_completed") or stored == approval))
            ):
                if ctx.get("cleanup_completed"):
                    return {"row": number, "status": "needs-input", "note": "旧版の PDF には掃除を照合できる共有証跡がありません"}
                if ctx["dry_run"] and valid_approval:
                    result["approval_sha256"] = stored
                return {**result, "legacy": True}
            if properties.get("contractShare") == "sent" and valid_approval:
                if ctx["dry_run"]:
                    return {**result, "approval_sha256": stored}
                if approval and approval != stored:
                    return {**result, "note": "確定済み PDF の承認値は指定した承認値と異なります"}
                _, draft_id = _draft_document(row)
                if draft_id:
                    try:
                        ledger.release_completed_finalization(
                            ctx["token"], ctx["cfg"]["spreadsheet_id"], ctx["title"], number, draft_id, stored,
                        )
                    except (OSError, ValueError, KeyError, config_auth.ConfigError):
                        status = "needs-input" if ctx.get("cleanup_completed") else "completed"
                        return {**result, "status": status, "note": "PDF は確定済みです。残った台帳ロックを確認してください"}
                if not ledger.clear_finalization_pdf(
                    ctx["token"], ctx["cfg"]["spreadsheet_id"], stored, match[1],
                ):
                    status = "needs-input" if ctx.get("cleanup_completed") else "completed"
                    return {**result, "status": status, "note": "PDF は確定済みです。残った予約を確認してください"}
                return result
    return {"row": number, "status": "stale-preview", "note": "確定済み行の PDF と共有証跡を照合できません"}


SHARE_SOURCE_KEY = "contractShareSource"
SHARE_SOURCES = ("slack_reply", "manual_confirmation")


def _share_confirmation(file_id, source):
    return {"slack_share_confirmation": {"file_id": file_id, "source": source}}


def _mark_pdf_shared(token, file_id, approval_sha256, source):
    """Slack の返信か利用者の確認で共有を確かめたとき、sent と根拠を 1 回の PATCH で PDF に残す。

    根拠を結果にだけ持つと、sent の後で台帳の書き戻しなどが失敗したときに失われ、次の実行は
    sent を見て根拠のないまま完了する。根拠を sent と別の要求で書くと、その間で止まった後に
    自動投稿で sent になったとき、使われなかった根拠が残る。render.set_pdf_share_state は
    承認値と共有状態の 2 つしか書かないので、同じ要求に根拠を加えてここで送る。
    """
    config_auth.gapi_send(
        f"{render.DRIVE}/{file_id}?supportsAllDrives=true", token, method="PATCH",
        json_body={"appProperties": {"contractFinalization": approval_sha256,
                                     "contractShare": "sent", SHARE_SOURCE_KEY: source}},
    )


def _share_evidence(file_id, properties):
    """PDF の properties から共有の根拠を結果の形で返す。sent でない PDF、自動投稿と旧版の PDF には根拠が無い。

    sent を見て結果を返す経路 (未完了の行の再実行と、台帳が completed の行) は、すべてここを通す。
    経路ごとに読み出しを書くと、sent の後のどの操作で止まったかによって根拠が結果と記録から抜ける。
    """
    if not isinstance(properties, dict) or properties.get("contractShare") != "sent":
        return {}
    source = properties.get(SHARE_SOURCE_KEY)
    return _share_confirmation(file_id, source) if source in SHARE_SOURCES else {}


def _share_approved_pdf(cfg, token, thread_ts, file_id, pdf_url, approval_sha256, share_state,
                        manual_resolution=None, *, share_receipt=None):
    import slack_notify
    from slack_common import slack_token

    if share_state == "sent":
        return
    if not isinstance(share_state, str) or not re.fullmatch(r"pending|legacy|posting(?::[0-9]+)?", share_state):
        raise ValueError("PDF の共有状態が不正です")
    if share_state != "pending" or manual_resolution == "sent":
        try:
            posted = slack_notify.has_finalization_reply(cfg, thread_ts, pdf_url)
        except (OSError, ValueError, RuntimeError, config_auth.ConfigError, KeychainError):
            if manual_resolution is None:
                return {"status": "needs-input", "note": f"Slack の元スレッドで PDF {file_id} の共有を確認してください（返信一覧を確認できません）"}
            posted = False
        if posted or manual_resolution == "sent":
            source = "slack_reply" if posted else "manual_confirmation"
            _mark_pdf_shared(token, file_id, approval_sha256, source)
            if share_receipt is not None:
                share_receipt.update(_share_confirmation(file_id, source))
            return
        if manual_resolution == "pending":
            render.set_pdf_share_state(token, file_id, "pending", approval_sha256)
            return {"status": "share-ready", "note": "未投稿の確認を記録しました。同じ承認で確定を再実行してください"}
        return {"status": "needs-input", "note": f"Slack の元スレッドで PDF {file_id} の共有を確認してください（自動再送は保留）"}
    if manual_resolution is not None:
        return {"status": "share-ready", "note": "未投稿を確認済みです。同じ承認で確定を再実行してください"}
    try:
        posting_token = slack_token(cfg)
    except (OSError, ValueError, RuntimeError, config_auth.ConfigError, KeychainError):
        return {"status": "needs-input", "note": "Slack のトークンを取得できません。認証設定を確認して再実行してください"}
    render.set_pdf_share_state(token, file_id, "posting", approval_sha256)
    try:
        text = f"📄 提出用PDF(黄色除去版)を作成しました: {pdf_url}"
        if not slack_notify.post(cfg, text, thread_ts=thread_ts, token=posting_token):
            raise RuntimeError("Slack の投稿結果を確認できません")
    except slack_notify.SlackRejected:
        render.set_pdf_share_state(token, file_id, "pending", approval_sha256)
        raise
    except (OSError, ValueError, RuntimeError):
        return {"status": "needs-input", "note": f"Slack の投稿結果が不明です。元スレッドで PDF {file_id} の共有を確認してください"}
    render.set_pdf_share_state(token, file_id, "sent", approval_sha256)


class AfterSharing:
    """PDF を sent にした後に、確定の実行が外部 (台帳・Drive・Slack・認証) へ出る操作の境界。

    sent の後で止まると、共有を確かめた根拠は PDF の appProperties にしか残らず、次の実行はそこから根拠を戻す。
    どの操作で止まっても戻せることを、試験は OPERATIONS の各操作に失敗を注入して確かめる。共有の後に
    この境界の外から外部の module に触れる呼び出し (helper を重ねたもの・別名・属性に入れた関数を含む) は、
    試験が外部の module の公開関数と通信の口をすべて差し替えて捕まえる。
    メソッドごとに台帳の再読込、書き戻し、予約の掃除、ロックの解除を担当する。
    共有の後に外部への操作を足すときは、ここにメソッドを足し、OPERATIONS に走る順で並べる。
    台帳ロックの解除は context manager の終了時にこの境界を通る。共有前の中断でも同じ解除を呼ぶ。
    再実行時に台帳が completed なら、確定済みの行と承認を照合して残ったロックと予約を掃除する。
    """

    OPERATIONS = ("ledger_header", "write_back", "clear_reservation", "release_lock")

    def __init__(self, ctx, row_filter, scope):
        self._ctx = ctx
        self._row_filter = row_filter
        self._token = ctx["token"]
        self._spreadsheet = scope["spreadsheet"]

    def ledger_header(self, row):
        """台帳の対象行を読み直し、確定を始めたときの行と同じなら見出しを返す。"""
        return _approved_ledger_header(self._ctx, row, self._row_filter)

    def write_back(self, header, updates):
        ledger.writeback_finalization(self._token, self._spreadsheet, header, self._row_filter, updates)

    def clear_reservation(self, approval_sha256, file_id):
        return ledger.clear_finalization_pdf(self._token, self._spreadsheet, approval_sha256, file_id)

    def release_lock(self):
        ledger.release_finalization(self._token, self._spreadsheet, self._row_filter)


def _publish_approved_draft(ctx, row, row_filter, scope, approval_sha256):
    number = row["_row_number"]
    token = ctx["token"]
    draft_id = scope["draft_id"]
    folder = scope["folder"]
    version = scope["draft_version"]
    if not _approved_ledger_header(ctx, row, row_filter):
        return {"row": number, "status": "stale-preview", "note": "台帳の対象行・必須列を確認してください"}
    recovery = ctx.get("slack_recovery")
    if recovery:
        resolution, checked_id = recovery
        file_id = render.find_finalized_pdf(token, folder, approval_sha256)
        if file_id is None or file_id != checked_id:
            return {"row": number, "status": "needs-input", "note": "確認した PDF ID がこの承認の保存済み PDF と一致しません"}
    else:
        resolution = None
        file_id = ledger.reserve_finalization_pdf(
            token, scope["spreadsheet"], approval_sha256,
            lambda: render.find_finalized_pdf(token, folder, approval_sha256) or render.generate_pdf_id(token),
        )
    share_state = render.load_finalized_pdf(token, file_id, folder, approval_sha256)
    if share_state is None:
        if recovery:
            return {"row": number, "status": "needs-input", "note": "確認した PDF を Drive から読み取れません"}
        with tempfile.TemporaryDirectory(prefix="contract-finalize-") as directory:
            path = os.path.join(directory, "draft.docx")
            with open(path, "wb") as document_file:
                document_file.write(render.export_draft(ctx["token"], draft_id))
            if render.draft_version(ctx["token"], draft_id) != version:
                return {"row": number, "status": "stale-preview", "note": "出力中に下書きの版が変わりました"}
            clean = os.path.join(directory, "clean.docx")
            docx_fill.export_without_yellow(path, clean)
            stored_id, _ = render.store_pdf(
                token, clean, _filename(row, ctx["title"]), folder,
                approval_sha256=approval_sha256, file_id=file_id,
            )
            if stored_id != file_id:
                raise ValueError("発行された PDF の ID が予約と一致しません")
        share_state = "pending"
    if not _approved_ledger_header(ctx, row, row_filter) or render.draft_version(token, draft_id) != version:
        return {"row": number, "status": "stale-preview", "note": "台帳の対象行が変わりました"}
    pdf_url = f"https://drive.google.com/file/d/{file_id}/view"
    # 前の実行が sent の後で止まっていれば、PDF に残した根拠をこの実行の結果へ戻す。
    share_receipt = (_share_evidence(file_id, render.finalized_pdf_properties(token, file_id, folder))
                     if share_state == "sent" else {})
    blocked = _share_approved_pdf(ctx["cfg"], token, scope["thread_ts"], file_id, pdf_url,
                                  approval_sha256, share_state, resolution, share_receipt=share_receipt)
    if blocked:
        return {"row": number, **blocked}
    # ここから先は PDF が sent なので、外部への操作は AfterSharing を通す。
    after = AfterSharing(ctx, row_filter, scope)
    header = after.ledger_header(row)
    if not header:
        return {"row": number, "status": "stale-preview", "note": "共有後に台帳の対象行が変わりました", **share_receipt}
    updates = {"PDF_URL": pdf_url, "ステータス": "completed", "更新日時": _now()}
    after.write_back(header, updates)
    after.clear_reservation(approval_sha256, file_id)
    return {"row": number, "status": "completed", "pdf_url": pdf_url, **share_receipt}


def _approved_ledger_header(ctx, row, row_filter):
    header, current = ledger.read_finalization_row(
        ctx["token"], ctx["cfg"]["spreadsheet_id"], ctx["title"], row_filter,
    )
    if any(ledger._resolve_col(header, field) is None for field in ("ステータス", "PDF_URL", "更新日時")):
        return None
    expected = {key: value for key, value in row.items() if key != "_row_number"}
    return header if current == expected else None


def _handle_legacy(ctx, row):
    """legacy: 後方互換の1パス即時生成(Docs黄色版 + PDF即時 + 台帳 completed)。
    呼出元が --phase を指定しない場合のフォールバック経路。テスト/単発実行で価値あり。"""
    type_map, warnings, halt = _prepare_validation(ctx, row)
    if halt:
        return halt
    base, out_yellow, out_clean, drift, appendices, halt = _fill_documents(ctx, row, type_map)
    if halt:
        for p in (out_yellow, out_clean):
            try: os.unlink(p)
            except OSError: pass
        return halt
    if ctx["dry_run"]:
        for p in (out_yellow, out_clean):
            try: os.unlink(p)
            except OSError: pass
        return {"row": row["_row_number"], "status": "dry-run", "file": base,
                "drift": drift, "warnings": warnings, "appendices": appendices, "phase": "legacy"}
    folder = ctx["cfg"][type_map["output_folder_key"]]
    ts = _now()
    try:
        doc_id, doc_url = render.upload_as_gdoc(ctx["token"], out_yellow, base, folder)
        _, pdf_url = render.store_pdf(ctx["token"], out_clean, base, folder)
    finally:
        for p in (out_yellow, out_clean):
            try: os.unlink(p)
            except OSError: pass
    updates = {
        "ファイル名": base + ".docx", "契約書URL": doc_url, "PDF_URL": pdf_url,
        "ステータス": "completed", "冪等キー": ledger.idempotency_key(row),
        "作成日時": row.get("作成日時（自動記入）") or ts, "更新日時": ts,
    }
    if appendices:
        updates["別紙URL"] = doc_url
    ledger.writeback(ctx["token"], ctx["cfg"]["spreadsheet_id"], ctx["title"],
                     row["_row_number"], updates, ctx["dry_run"])
    return {"row": row["_row_number"], "status": "completed", "file": base,
            "doc_url": doc_url, "pdf_url": pdf_url, "warnings": warnings,
            "appendices": appendices}


PHASE_HANDLERS = {
    "draft": _handle_draft,
    "poll": _handle_poll,
    "finalize": _handle_finalize,
    "legacy": _handle_legacy,
}

# phase → skill 名 (goal_seek_log のファイル分離キー)。H3: ハードコード排除。
# draft/legacy は run-contract-generate, poll/finalize は run-contract-finalize に紐づく。
PHASE_TO_SKILL = {
    "draft": "run-contract-generate",
    "legacy": "run-contract-generate",
    "poll": "run-contract-finalize",
    "finalize": "run-contract-finalize",
}


def phase_to_skill(phase):
    """phase → 所属 skill 名。ハンドラ外からも参照する単一 SSOT。"""
    return PHASE_TO_SKILL.get(phase or "legacy", "run-contract-generate")


def process_row(token, cfg, mapping, t_key, title, row, dry_run, allow_drift, strict, phase=None, *,
                approval_sha256=None, cleanup_completed=False, slack_recovery=None):
    """phase ディスパッチャ。phase=None は legacy フォールバック(DeprecationWarning)。"""
    if phase is None:
        print("[DeprecationWarning] --phase 未指定。legacy(1パス即時生成)へフォールバック。"
              "今後は --phase draft|poll|finalize|legacy を明示してください。", file=sys.stderr)
        phase = "legacy"
    handler = PHASE_HANDLERS.get(phase)
    if handler is None:
        raise SystemExit(f"unknown phase: {phase}")
    ctx = {"token": token, "cfg": cfg, "mapping": mapping, "t_key": t_key, "title": title,
           "dry_run": dry_run, "allow_drift": allow_drift, "strict": strict,
           "approval_sha256": approval_sha256, "cleanup_completed": cleanup_completed, "slack_recovery": slack_recovery}
    return handler(ctx, row)


def _run_phase(token, cfg, mapping, a, phase):
    """1フェーズ分を処理して results を返す。

    H3: phase 末尾で goal_seek_log.record_iteration を呼び、skill 別ファイル
    ({skill}-progress.json / {skill}-intermediate.jsonl) に記録する。
    skill は --skill 明示があればそれを優先、未指定なら phase_to_skill(phase) で導出。
    """
    scope = ["individual", "corporate"] if a.type == "all" else [a.type]
    results = []
    for t_key in scope:
        title = TYPES[t_key]
        schema_state = getattr(a, "_schema_report", {}).get(title)
        if a.dry_run and schema_state == "would-create":
            print(f"[{title}][phase={phase or 'legacy'}] シート未作成(dry-runのため読取スキップ)")
            continue
        _, rows = ledger.read_rows(token, cfg["spreadsheet_id"], title)
        targets = ledger.select_target_rows(rows, ledger.phase_filter(phase))
        if a.row:
            targets = [r for r in targets if r["_row_number"] == a.row]
            if phase == "finalize" and not targets:
                targets = [r for r in rows if r["_row_number"] == a.row
                           and (r.get("ステータス") or "").strip() == "completed"]
        print(f"[{title}][phase={phase or 'legacy'}] 対象 {len(targets)} 行")
        for row in targets:
            approval = {"approval_sha256": a.approval_sha256} if phase == "finalize" else {}
            if getattr(a, "cleanup_completed", False):
                approval["cleanup_completed"] = True
            if getattr(a, "confirm_slack_posted", None):
                approval["slack_recovery"] = ("sent", a.confirm_slack_posted)
            if getattr(a, "confirm_slack_not_posted", None):
                approval["slack_recovery"] = ("pending", a.confirm_slack_not_posted)
            res = process_row(token, cfg, mapping, t_key, title, row,
                              a.dry_run, a.allow_drift, a.strict, phase, **approval)
            res["type"] = title
            results.append(res)
            print(f"  row{res['row']}: {res['status']}"
                  + (f" {res.get('file','')}" if res.get("file") else "")
                  + (f" 欠損={res.get('missing')}" if res.get("missing") else ""))
            if res.get("approval_sha256"):
                if res.get("draft_url"):
                    print(f"    draft={res['draft_url']} version={res['draft_version']} approval_sha256={res['approval_sha256']}")
                else:
                    print(f"    PDF approval_sha256={res['approval_sha256']}")
    import goal_seek_log
    import feedback_loop
    skill = getattr(a, "skill", None) or phase_to_skill(phase)
    goal_seek_log.record_iteration(skill, results, a.progress_dir, a.dry_run)

    # O39: 正負シグナルを feedback_loop に蓄積し次周回 directive に反映 (片肺解消)。
    # 判定根拠: phase=finalize 完了 or status=completed/approved は positive、
    # drift/invalid/needs-input/timeout/error は negative。dry-run は記録対象外。
    if not a.dry_run:
        for r in results:
            status = r.get("status")
            evidence = {"phase": phase, "row": r.get("row"), "type": r.get("type"),
                        "file": r.get("file")}
            if status in ("completed", "approved") or (
                    phase == "finalize" and status == "completed"):
                feedback_loop.record_positive(
                    skill, signal=f"{phase}:{status}", evidence=evidence,
                    eval_log_dir=a.progress_dir)
            elif status in ("drift", "invalid", "needs-input", "timeout", "error"):
                neg_evidence = dict(evidence)
                if r.get("drift"):
                    neg_evidence["drift"] = r["drift"]
                if r.get("errors"):
                    neg_evidence["errors"] = r["errors"]
                if r.get("missing"):
                    neg_evidence["missing"] = r["missing"]
                feedback_loop.record_negative(
                    skill, signal=f"{phase}:{status}", evidence=neg_evidence,
                    eval_log_dir=a.progress_dir)
    return results


def main():
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("--type", choices=["individual", "corporate", "all"], default="all")
    p.add_argument("--phase", choices=["draft", "poll", "finalize", "legacy", "all"],
                   help="状態マシン: draft(Docs+通知)/poll(承認検知)/finalize(PDF+共有)/"
                        "legacy(後方互換の1パス即時生成: Docs+PDF同時)/all(draft→poll→finalize順次)。"
                        "未指定時は legacy にフォールバック(DeprecationWarning)")
    p.add_argument("--row", type=int, help="特定の台帳行番号のみ処理")
    p.add_argument("--approval-sha256", help="確定のプレビューが返した対象・文書版・共有先の SHA-256")
    recovery = p.add_mutually_exclusive_group()
    recovery.add_argument("--recover-lock", action="store_true", help="中断して残った確定ロックの確認・解除")
    recovery.add_argument("--cleanup-completed", action="store_true", help="台帳が確定済みの行に残った PDF 予約を掃除")
    recovery.add_argument("--confirm-slack-posted", metavar="PDF_ID", help="元スレッドで確認した PDF の共有を記録")
    recovery.add_argument("--confirm-slack-not-posted", metavar="PDF_ID", help="未投稿を確認し、次回の確定で共有できる状態に戻す")
    p.add_argument("--config")
    p.add_argument("--dry-run", action="store_true", help="台帳書込・Drive保存をしない")
    p.add_argument("--allow-drift", action="store_true", help="未置換残存でも続行")
    p.add_argument("--strict", action="store_true", help="欠損必須列で異常終了")
    p.add_argument("--progress-dir", default="eval-log", help="ゴールシーク周回記録の出力先")
    p.add_argument("--skill", default=None,
                   help="goal_seek_log のファイル分離キー。未指定なら phase から自動導出 "
                        "(draft/legacy→run-contract-generate, poll/finalize→run-contract-finalize)")
    a = p.parse_args()
    verified_pdf = a.confirm_slack_posted or a.confirm_slack_not_posted
    if (a.cleanup_completed or verified_pdf) and (a.phase != "finalize" or a.dry_run):
        p.error("PDF の復旧には書込モードの --phase finalize が必要です")
    if verified_pdf and not re.fullmatch(r"[A-Za-z0-9_-]+", verified_pdf):
        p.error("確認した Drive PDF の ID を指定してください")
    if a.cleanup_completed and a.approval_sha256 is not None:
        p.error("--cleanup-completed では PDF に保存された承認値を使います")
    if a.recover_lock and (a.phase != "finalize" or a.type == "all" or not a.row or a.row < 2):
        p.error("確定ロックには --phase finalize --type individual|corporate --row N が必要です")
    if a.phase == "all" and not a.dry_run:
        p.error("確定の書き込みは単一の台帳・行を指定して独立に実行してください")
    if a.phase == "finalize" and not a.dry_run:
        if (a.type == "all" or not a.row or a.row < 2
                or (not a.cleanup_completed and not re.fullmatch(r"[0-9a-f]{64}", a.approval_sha256 or ""))):
            p.error("確定には --type individual|corporate、--row N、--approval-sha256 が必要です")

    cfg = config_auth.load_config(a.config)
    token = config_auth.get_access_token(cfg)
    if a.recover_lock:
        try:
            title = TYPES[a.type]
            _, rows = ledger.read_rows(token, cfg["spreadsheet_id"], title)
            draft_id = next((_draft_document(row)[1] for row in rows if row["_row_number"] == a.row), None)
            if not draft_id:
                raise ValueError("解除対象の下書き Google Docs を確認できません")
            outcome = ledger.recover_finalization(
                token, cfg["spreadsheet_id"], title, a.row, draft_id, a.approval_sha256, a.dry_run,
            )
            print(json.dumps(outcome, ensure_ascii=False))
        except (OSError, ValueError, KeyError, config_auth.GoogleAPIError) as exc:
            print(f"確定ロック: {exc}", file=sys.stderr)
            return 1
        return 0
    mapping = docx_fill.load_mapping()

    ensure = ledger.ensure_schema(token, cfg["spreadsheet_id"], a.dry_run or a.phase == "finalize")
    a._schema_report = ensure
    print(f"[schema] {ensure}")

    if a.phase == "all":
        phases = ["draft", "poll", "finalize"]
    elif a.phase is None:
        print("[DeprecationWarning] --phase 未指定。legacy にフォールバック。", file=sys.stderr)
        phases = ["legacy"]
    else:
        phases = [a.phase]
    results = []
    for ph in phases:
        results.extend(_run_phase(token, cfg, mapping, a, ph))

    # サマリ
    done = sum(1 for r in results if r["status"] == "completed")
    print(f"\n=== 完了 {done}/{len(results)} ===")
    for r in results:
        if r["status"] == "completed":
            artifact_url = r.get("doc_url") or r["pdf_url"]
            label = "旧版で完了 " if r.get("legacy") else ""
            print(f"  ✅ {r['type']} row{r['row']}: {label}{artifact_url}")
            if r.get("note"):
                print(f"    {r['note']}")
        elif r["status"] != "dry-run":
            print(f"  ⚠️ {r['type']} row{r['row']}: {r['status']} {r.get('note') or r.get('errors') or ''}")

    # H3: record_iteration は _run_phase 内で phase ごとに呼ぶよう移設済。
    # ここでは追加呼出しない (skill 別ファイルへの混入防止)。
    if a.phase == "finalize" and not a.dry_run and done != 1:
        return 0 if a.confirm_slack_not_posted and len(results) == 1 and results[0]["status"] == "share-ready" else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
