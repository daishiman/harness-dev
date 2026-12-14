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
    patch.object(sys, "argv", ["engine", "--phase", "finalize"]),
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
