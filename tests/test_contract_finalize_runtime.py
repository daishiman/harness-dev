"""契約確定の完了表示と入力エラーを、外部サービスを使わず検証する。"""

import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "contract-generator"


def _run_local(code):
    return subprocess.run(
        [sys.executable, "-c", code], cwd=PLUGIN, text=True, capture_output=True
    )


def test_pdf_only_receipt_displays_completion():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
with (
    patch.object(sys, "argv", ["engine", "--phase", "finalize", "--type", "individual",
                               "--row", "7", "--approval-sha256", "a" * 64]),
    patch.object(engine.config_auth, "load_config", return_value={"spreadsheet_id": "test"}),
    patch.object(engine.config_auth, "get_access_token", return_value="test"),
    patch.object(engine.docx_fill, "load_mapping", return_value={}),
    patch.object(engine.ledger, "ensure_schema", return_value={}),
    patch.object(engine, "_run_phase", return_value=[{
        "status": "completed", "row": 7, "type": "individual", "pdf_url": "https://example.invalid/pdf"
    }]),
):
    sys.exit(engine.main())
""")
    assert proc.returncode == 0, proc.stderr
    assert "row7: https://example.invalid/pdf" in proc.stdout


def test_bank_validation_does_not_expose_input():
    proc = _run_local("""
import sys
sys.path.insert(0, "lib")
from validate import validate_row
errors, warnings = validate_row({
    "振込先_口座番号": "１２３４５６７",
    "振込先_口座種類": "invalid-bank-kind",
    "振込先_口座名義（フリガナ）": "口座氏名",
}, {})
assert len(errors) == 2 and len(warnings) == 1
print(*errors, *warnings)
""")
    assert proc.returncode == 0, proc.stderr
    assert "口座番号" in proc.stdout
    for value in ("１２３４５６７", "invalid-bank-kind", "口座氏名"):
        assert value not in proc.stdout


def test_finalize_wrapper_removes_other_phase_flags():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "skills/run-contract-finalize/scripts")
import finalize
with patch.object(sys, "argv", ["finalize", "--phase=legacy", "--phase", "all", "--dry-run"]):
    with patch.object(finalize.engine, "main", side_effect=lambda: print(sys.argv[1:])):
        finalize.main()
""")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "['--phase', 'finalize', '--dry-run']"


def test_clean_copy_preserves_template_highlight_other_than_yellow():
    proc = _run_local("""
import sys
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, "lib")
import docx_fill
runs = [SimpleNamespace(font=SimpleNamespace(highlight_color=value)) for value in ("yellow", "cyan", None)]
with patch.object(docx_fill, "_iter_paragraphs", return_value=[SimpleNamespace(runs=runs)]):
    docx_fill.strip_highlights(object())
assert [run.font.highlight_color for run in runs] == [None, "cyan", None]
""")
    assert proc.returncode == 0, proc.stderr


def test_finalize_rejects_abbreviated_phase_before_loading_configuration():
    proc = subprocess.run(
        [sys.executable, str(PLUGIN / "skills/run-contract-finalize/scripts/finalize.py"), "--phas=legacy"],
        cwd=PLUGIN, text=True, capture_output=True,
    )
    assert proc.returncode == 2, proc.stderr
    assert "--phas=legacy" in proc.stderr


def test_finalize_rejects_unscoped_write_before_loading_configuration():
    proc = _run_local("""
import sys
sys.path.insert(0, "lib")
import engine
sys.argv = ["engine", "--phase", "finalize", "--type", "individual"]
engine.main()
""")
    assert proc.returncode == 2, proc.stderr
    assert "--row N" in proc.stderr


def test_finalize_rejects_a_different_document_version_before_external_writes():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
ctx = {
    "token": "synthetic", "t_key": "individual", "title": "個人",
    "mapping": {"individual": {"output_folder_key": "individual_folder"}},
    "cfg": {"spreadsheet_id": "fixture", "individual_folder": "folder", "slack_channel": "channel"},
    "dry_run": True,
}
row = {"_row_number": 2, "契約書URL（自動記入）": "https://docs.google.com/document/d/draft/edit",
       "Slack_メッセージTS": "12.3"}
with (
    patch.object(engine.render, "draft_version", side_effect=["16", "17"]),
    patch.object(engine.render, "store_pdf") as store,
    patch.object(engine.render, "export_draft") as export,
    patch.object(engine.ledger, "writeback") as writeback,
):
    preview = engine._handle_finalize(ctx, row)
    assert preview["draft_version"] == "16" and len(preview["approval_sha256"]) == 64
    ctx.update(dry_run=False, approval_sha256=preview["approval_sha256"])
    result = engine._handle_finalize(ctx, row)
    assert result["status"] == "stale-preview"
    store.assert_not_called()
    export.assert_not_called()
    writeback.assert_not_called()
""")
    assert proc.returncode == 0, proc.stderr


def test_finalize_reuses_saved_pdf_if_slack_sharing_needs_retry():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
import slack_notify
from contextlib import nullcontext
ctx = {
    "token": "synthetic", "t_key": "individual", "title": "個人",
    "mapping": {"individual": {"output_folder_key": "individual_folder"}},
    "cfg": {"spreadsheet_id": "fixture", "individual_folder": "folder", "slack_channel": "channel"},
    "dry_run": True,
}
row = {"_row_number": 2, "契約書URL（自動記入）": "https://docs.google.com/document/d/draft/edit",
       "Slack_メッセージTS": "12.3"}
pdf = "https://drive.google.com/file/d/fixture/view"
header = ["ステータス", "PDF_URL", "更新日時"]
row_filter = {"developerMetadataLookup": {"metadataId": 1}}
current_row = {key: value for key, value in row.items() if key != "_row_number"}
with (
    patch.object(engine.render, "draft_version", return_value="16"),
    patch.object(engine.render, "find_finalized_pdf", side_effect=[None, pdf]),
    patch.object(engine.render, "export_draft", return_value=b"docx"),
    patch.object(engine.docx_fill, "export_without_yellow"),
    patch.object(engine.render, "store_pdf", return_value=("fixture", pdf)) as store,
    patch.object(slack_notify, "post", side_effect=[RuntimeError("mock Slack"), "123"]),
    patch.object(engine.ledger, "bind_finalization", side_effect=lambda *args: nullcontext(row_filter)),
    patch.object(engine.ledger, "read_finalization_row", return_value=(header, current_row)),
    patch.object(engine.ledger, "writeback_finalization") as writeback,
):
    preview = engine._handle_finalize(ctx, row)
    ctx.update(dry_run=False, approval_sha256=preview["approval_sha256"])
    try:
        engine._handle_finalize(ctx, row)
    except RuntimeError as exc:
        assert str(exc) == "mock Slack"
    else:
        raise AssertionError("Slack failure was hidden")
    writeback.assert_not_called()
    result = engine._handle_finalize(ctx, row)
    assert result["status"] == "completed"
    store.assert_called_once()
    writeback.assert_called_once()
    assert writeback.call_args.args[3] == row_filter
    assert writeback.call_args.args[4]["PDF_URL"] == pdf
    with (
        patch.object(engine.ledger, "read_finalization_row", return_value=(header, None)),
        patch.object(engine.render, "find_finalized_pdf", return_value=pdf),
        patch.object(slack_notify, "post") as post,
    ):
        assert engine._handle_finalize(ctx, row)["status"] == "stale-preview"
        post.assert_not_called()
""")
    assert proc.returncode == 0, proc.stderr


def test_finalization_writeback_targets_the_bound_row_after_reordering():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import ledger
header = ["案件No", "PDF_URL", "ステータス", "更新日時"]
row_filter = {"developerMetadataLookup": {"metadataId": 12, "metadataKey": "contract-finalizing"}}
with patch.object(ledger.config_auth, "gapi_send", return_value={"totalUpdatedRows": 1}) as send:
    ledger.writeback_finalization("token", "book", header, row_filter,
                                  {"PDF_URL": "pdf", "ステータス": "completed", "更新日時": "date"})
url = send.call_args.args[0]
assert url.endswith("/values:batchUpdateByDataFilter")
assert send.call_args.kwargs["json_body"]["data"] == [
    {"dataFilter": row_filter, "values": [[None, "pdf", "completed", "date"]]}
]
""")
    assert proc.returncode == 0, proc.stderr


def test_finalize_removes_yellow_from_body_links_and_headers_only():
    proc = _run_local("""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile
sys.path.insert(0, "lib")
from docx_fill import export_without_yellow
part = ('<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:hyperlink><w:r><w:rPr><w:highlight w:val="yellow"/></w:rPr>'
        '<w:t>契約</w:t></w:r></w:hyperlink>'
        '<w:r><w:rPr><w:highlight w:val="cyan"/></w:rPr></w:r></w:p>')
with TemporaryDirectory() as directory:
    original = Path(directory) / "original.docx"
    cleaned = Path(directory) / "cleaned.docx"
    with zipfile.ZipFile(original, "w") as archive:
        archive.writestr("word/document.xml", part)
        archive.writestr("word/header1.xml", part)
        archive.writestr("word/media/image.png", b"fixture")
    export_without_yellow(original, cleaned)
    with zipfile.ZipFile(cleaned) as archive:
        for name in ("word/document.xml", "word/header1.xml"):
            xml = archive.read(name).decode()
            assert 'w:val="yellow"' not in xml
            assert 'w:val="cyan"' in xml and '契約' in xml
        assert archive.read("word/media/image.png") == b"fixture"
""")
    assert proc.returncode == 0, proc.stderr
