"""validate-diagram-information.py が読めない入力を traceback ではなく理由と exit 2 で返すことを確かめる。

読めない入力 (存在しない・ディレクトリ・UTF-8 でない) は「見るものが無かった」(skipped) とも
「合格」とも違う。traceback で止まると後ろの入力の指摘と集計が出ず、exit 1 は「検査で指摘あり」と
区別できない。読めた入力の指摘と集計は出したうえで、全体を exit 2 にする。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

_VALIDATOR = Path(__file__).resolve().parent.parent / "scripts" / "validate-diagram-information.py"
# 参照の取りこぼしで error が出る最小の ER 宣言。読めた入力の指摘が出続けることを見る。
_ER = {"entities": [{"name": "受注", "fields": ["受注番号"]}, {"name": "請求", "fields": ["請求番号", "受注番号"]}],
       "relations": []}


def _run(*paths: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", "-B", str(_VALIDATOR), *map(str, paths)], capture_output=True, text=True,
    )


def _summary(out: str) -> dict[str, str]:
    m = re.search(r"diagram information contract: (.*) -> (\w+)$", out, re.M)
    assert m, out
    fields = dict(item.split("=") for item in m[1].split())
    fields["verdict"] = m[2]
    return fields


@pytest.mark.parametrize(
    ("name", "make", "exception"),
    [
        ("bad.html", lambda p: p.write_bytes(b"<html>\xff\xfe</html>"), "UnicodeDecodeError"),
        ("bad.json", lambda p: p.write_bytes(b'{"entities": "\xff"}'), "UnicodeDecodeError"),
        ("dir.html", lambda p: p.mkdir(), "IsADirectoryError"),
        ("dir.json", lambda p: p.mkdir(), "IsADirectoryError"),
        ("missing.html", lambda p: None, "FileNotFoundError"),
    ],
    ids=["non-utf8-html", "non-utf8-json", "directory-html", "directory-json", "missing-html"],
)
def test_unreadable_input_exits_2_with_reason(tmp_path, name, make, exception):
    target = tmp_path / name
    make(target)

    proc = _run(target)

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "Traceback" not in proc.stderr
    assert f"{target}: 読めない入力です ({exception}: " in proc.stderr
    summary = _summary(proc.stdout)
    assert (summary["targets"], summary["inspected"], summary["skipped"], summary["unreadable"]) == ("1", "0", "0", "1")
    assert summary["verdict"] == "ERROR"


def test_unreadable_input_keeps_findings_of_readable_inputs(tmp_path):
    er = tmp_path / "er.json"
    er.write_text(json.dumps(_ER, ensure_ascii=False), encoding="utf-8")
    plain = tmp_path / "plain.html"
    plain.write_text("<html><p>図はありません</p></html>", encoding="utf-8")
    broken = tmp_path / "broken.html"
    broken.write_bytes(b"\xff")

    proc = _run(broken, er, plain)

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert any(line.startswith("[error] I-ER-REF er.json") for line in proc.stdout.splitlines())
    summary = _summary(proc.stdout)
    assert (summary["targets"], summary["inspected"], summary["skipped"], summary["unreadable"]) == ("3", "1", "1", "1")


@pytest.mark.parametrize(("document", "returncode", "verdict"), [(_ER, 1, "FAIL"), ({"title": "図なし"}, 0, "PASS")],
                         ids=["findings", "nothing-to-inspect"])
def test_readable_inputs_keep_previous_exit_codes(tmp_path, document, returncode, verdict):
    target = tmp_path / "spec.json"
    target.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")

    proc = _run(target)

    assert proc.returncode == returncode, proc.stdout + proc.stderr
    assert proc.stderr == ""
    summary = _summary(proc.stdout)
    assert summary["unreadable"] == "0" and summary["verdict"] == verdict


@pytest.mark.parametrize("exists", [False, True], ids=["missing", "exists"])
def test_unsupported_extension_exits_2(tmp_path, exists):
    target = tmp_path / "mistyped.htm"
    if exists:
        target.write_text("<html/>", encoding="utf-8")

    proc = _run(target)

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert f"{target}: 対応していない拡張子" in proc.stderr
    summary = _summary(proc.stdout)
    assert (summary["skipped"], summary["unreadable"], summary["verdict"]) == ("0", "1", "ERROR")
