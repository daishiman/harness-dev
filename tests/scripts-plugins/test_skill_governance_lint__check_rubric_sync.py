"""正本のハッシュが一致しても、派生の版や pin の誤りは検出する。"""

import hashlib
import json
import runpy
from pathlib import Path

import pytest


SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "plugins/skill-governance-lint/scripts/check-rubric-sync.py"
)


@pytest.mark.parametrize(
    ("version", "pin", "with_hash", "expected"),
    [
        ("1.6.0", "1.6.0", True, None),
        ("9.0.0", "1.6.0", True, "rubric_version mismatch"),
        ("1.6.0", "9.0.0", True, "upstream_version_pin mismatch"),
        ("1.6.0", None, True, "upstream_version_pin mismatch"),
        ("1.6.0", None, False, None),
    ],
)
def test_rubric_version_and_pin_are_checked(tmp_path, monkeypatch, capsys, version, pin, with_hash, expected):
    upstream = tmp_path / "upstream.json"
    derived = tmp_path / "derived.json"
    upstream.write_text(json.dumps({"rubric_version": "1.6.0"}), encoding="utf-8")
    doc = {"rubric_version": version}
    if pin is not None:
        doc["upstream_version_pin"] = pin
    if with_hash:
        doc["rubric_hash"] = hashlib.sha256(upstream.read_bytes()).hexdigest()
    derived.write_text(json.dumps(doc), encoding="utf-8")

    main = runpy.run_path(str(SCRIPT))["main"]
    monkeypatch.setitem(main.__globals__, "REPO_ROOT", tmp_path)
    monkeypatch.setitem(main.__globals__, "UPSTREAM", upstream)
    monkeypatch.setitem(main.__globals__, "DERIVED", derived)
    assert main() == (0 if expected is None else 1)
    result = capsys.readouterr()
    if expected is not None:
        assert expected in result.err
    else:
        assert result.out.startswith("OK:")
