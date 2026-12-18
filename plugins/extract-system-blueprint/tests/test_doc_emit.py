from __future__ import annotations

# /// script
# name: test-extract-system-blueprint-doc-emit
# purpose: C11 doc-emit の strict blueprint・redaction・screen・apply・生成物 CLI 契約を検証する
# inputs:
#   - C11 module / strict extraction and ledger fixtures
# outputs:
#   - pytest assertions and generated-contract evidence
# contexts: [C, E]
# network: false
# write-scope: pytest tmp_path only
# dependencies: [pytest, jsonschema]
# ///

import json
import subprocess
import sys
import venv
from pathlib import Path

import pytest


def test_schema_validation_requires_jsonschema_in_isolated_python(doc_emit, tmp_path, write_json):
    env = tmp_path / "venv"
    venv.create(env)
    interpreter = str(env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python"))
    validator = Path(doc_emit.__file__).resolve().parents[1] / "schemas/validate-system-blueprint.py"
    item = write_json(tmp_path / "blueprint.json", {"a": {"count": "x"}})
    schema = write_json(tmp_path / "schema.json", {
        "type": "object", "properties": {"a": {"type": "object", "properties": {"count": {"type": "integer"}}}},
    })
    validation_args = ["--blueprint", str(item), "--schema", str(schema)]
    invalid = subprocess.run([sys.executable, "-I", str(validator), *validation_args], capture_output=True, text=True)
    assert invalid.returncode == 1
    assert json.loads(invalid.stdout)["valid"] is False
    assert "a.count" in invalid.stderr

    for args in (validation_args, ["--self-test"]):
        missing = subprocess.run([interpreter, "-I", str(validator), *args], capture_output=True, text=True)
        assert missing.returncode == 2
        assert missing.stdout == ""
        assert "隔離モードの Python で jsonschema を読み込めません" in missing.stderr

    fixture = extraction_fixture()
    fixture["screens"] = []
    draft = tmp_path / "draft"
    emit = subprocess.run([
        interpreter, "-I", doc_emit.__file__, "--out-dir", str(draft),
        "--extraction", str(write_json(tmp_path / "extraction.json", fixture)),
        "--request-ledger", str(write_json(tmp_path / "ledger.json", _network_ledger())),
    ], capture_output=True, text=True)
    assert emit.returncode == 1
    assert json.loads(emit.stdout)["stage"] == "schema-parity"
    assert "隔離モードの Python で jsonschema を読み込めません" in emit.stderr
    assert not (draft / "sink-status.json").exists()


def test_schema_validation_resolves_sibling_schema_ref_without_deprecated_api(doc_emit, tmp_path, write_json):
    validator = Path(doc_emit.__file__).resolve().parents[1] / "schemas/validate-system-blueprint.py"
    schema = write_json(tmp_path / "probe.schema.json", {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": "https://harness/extract-system-blueprint/probe.schema.json",
        "type": "object",
        "properties": {"c": {"$ref": "fact-inference-confidence.schema.json#/$defs/confidence"}},
    })
    item = write_json(tmp_path / "blueprint.json", {"c": {"level": "certain", "rationale": "x"}})
    result = subprocess.run(
        [sys.executable, "-I", "-W", "error::DeprecationWarning", str(validator),
         "--blueprint", str(item), "--schema", str(schema)],
        capture_output=True, text=True,
    )
    assert result.returncode == 1, result.stderr
    assert json.loads(result.stdout)["valid"] is False
    assert "c.level: 'certain' is not one of" in result.stderr


def test_independent_palette_recount_uses_observed_color_properties(recount, doc_emit):
    draft = {"screens": [{
        "viewport": {"color_scheme": "light"}, "description": "リンク先の #abc は観測色ではない",
        "visual_formation_tree": {
            "paint": {"border_width_style_color": {"width": "1px", "style": "solid", "color": "#123"},
                      "box_shadow": [{"color": "rgba(12, 34, 56, 1)", "offset_x": "1px"}]},
            "typography": {"color": {"exact": "#fff", "provenance": "from style"}},
        },
    }], "design_tokens": {
        "palette": ["#112233", "#0c2238"], "theme_variants": [{"colors": ["#ffffff"]}],
        "brand": {"colors": ["#abc"]},
    }}
    assert recount.recount(draft) == {"observed_count": 3, "palette_count": 3, "orphan_count": 0, "orphans": []}

    draft["screens"][0]["visual_formation_tree"]["paint"]["foreground_color"] = "#abc"
    assert recount.recount(draft)["orphans"] == ["#aabbccff"]
    draft["screens"][0]["visual_formation_tree"]["pseudo_elements"] = {
        "selection": {"background_color": "#aabbcc", "typography": {"color": "#456"}},
        "placeholder": {"observation_status": "not_observed", "reason": "fixture", "color": "#e00"},
    }
    assert recount.recount(draft)["orphans"] == ["#445566ff", "#aabbccff"]
    observed = doc_emit._observed_colors(draft["screens"][0]["visual_formation_tree"])
    assert {"#445566ff", "#aabbccff"} <= observed
    assert "#ee0000ff" not in observed



def _network_ledger():
    """audit_network が受け入れる最小の取得台帳 (C09 の request-ledger.json と同じ形)。"""
    return {
        "origin": "https://example.com", "synthetic": False, "min_interval_ms": 2000, "required_interval_ms": 2000,
        "budget_reset_on_retry": False, "network_requests": 1, "snapshot_digests": {"https://example.com/": "b" * 64}, "preflight": {"requests": 0},
        "network_attempts": [{"origin": "https://example.com", "started_ms": 100, "ended_ms": 130,
                              "bytes": 12, "status": 200, "retry_after_ms": None}],
        "consumed_this_run": {"requests": 1, "bytes": 12, "pages": 1},
        "cumulative": {"requests": 1, "bytes": 12, "pages": 1},
        "limits": {"requests": 2, "bytes": 24, "pages": 2},
        "remaining_after": {"requests": 1, "bytes": 12, "pages": 1},
    }


def test_verdict_binds_screenshots_with_or_without_source_url(emitter):
    """source_url は C03 の screens[] 契約で任意なので、無い screen は PNG の SHA-256 だけで C15 行に照合する。"""
    row = {"mode": "snapshot-offline", "url": "https://example.com/", "snapshot_sha256": "b" * 64,
           "screenshot_sha256": "e" * 64}
    ledger = {**_network_ledger(), "browser_render": [row]}
    files = {"screens/a.png": "e" * 64, "screens/b.png": "f" * 64}
    with_url = {"screenshot_ref": "screens/a.png", "source_url": "https://example.com/"}
    without_url = {"screenshot_ref": "screens/a.png"}
    assert emitter.bind_screenshots(ledger, [with_url, without_url], files) is ledger
    assert emitter.audit_network(ledger)["within_budget"] is True
    for screen in ({**with_url, "source_url": "https://example.com/other"}, {"screenshot_ref": "screens/b.png"}):
        bound = emitter.audit_network(emitter.bind_screenshots(ledger, [screen], files))
        assert bound["within_budget"] is False and bound["concurrency_ok"] is False
    # 型の壊れた台帳・screens は例外にせず、audit_network の rejected (FAIL receipt) に落とす。
    broken = emitter.bind_screenshots({**ledger, "browser_render": None}, [with_url], files)
    assert emitter.audit_network(broken)["within_budget"] is False
    assert emitter.bind_screenshots(ledger, None, None) is ledger


def _verified_draft(doc_emit, tmp_path, write_json, capsys, ledger=None):
    """emit-verdict が --draft-dir で検証し直す実 draft を C11 で書き、(draft dir, draft_hash) を返す。"""
    src = tmp_path / "draft-src"
    src.mkdir(exist_ok=True)
    fixture = extraction_fixture()
    fixture["screens"] = []
    extraction = write_json(src / "extraction.json", fixture)
    led = write_json(src / "ledger.json", _network_ledger() if ledger is None else ledger)
    out = src / "draft"
    assert doc_emit.main(["--extraction", str(extraction), "--out-dir", str(out), "--request-ledger", str(led)]) == 0
    capsys.readouterr()
    return str(out), json.loads((out / "sink-status.json").read_text())["draft_hash"]


def test_verdict_rejects_invalid_assessment_instead_of_issuing_pass(tmp_path, write_json, emitter, doc_emit, capsys):
    from jsonschema import Draft7Validator

    assessment = {
        "findings": [],
        "observation_completeness": {"silent_gaps": 0, "key_screen_gaps": 0, "reasoned_gaps": 0},
        "load_policy_result": {"within_budget": True, "concurrency_ok": True, "notes": "fixture"},
        "gate_results": {key: {"status": "pass", "exit_code": 0} for key in ("mermaid_validate", "doc_emit_check_screens")},
        "recount": {"orphan_count": 0, "agrees_with_gate": True, "observed_count": 1, "palette_count": 1},
        "reconstruction": {"top_level_missing": 0, "open_questions": 0, "scaffold_derivable": True},
    }
    schema = Path(emitter.__file__).resolve().parents[1] / "schemas/verdict.schema.json"
    ledger = _network_ledger()
    verdict = emitter.build_receipt(assessment, "a" * 64, "2026-12-15T00:00:00+09:00", ledger)
    Draft7Validator(json.loads(schema.read_text())).validate(verdict)
    assert verdict["verdict"] == "PASS"
    assert emitter.decide(assessment)[0] == "FAIL"
    assert emitter.decide(assessment, {**ledger, "snapshot_digests": {}})[0] == "FAIL"
    ledger["browser_render"] = [{"mode": "snapshot-offline", "url": "https://example.com/", "snapshot_sha256": "b" * 64}]
    assert emitter.decide(assessment, ledger)[0] == "PASS"
    ledger["browser_render"][0]["snapshot_sha256"] = "c" * 64
    assert emitter.decide(assessment, ledger)[0] == "FAIL"
    # 再描画できなかった試み (C15 exit 3) は描画元 digest を持たなくてよいが、成果物の digest は持たない。
    failed = {"mode": "snapshot-offline", "url": "https://example.com/", "status": "browser-unavailable",
              "rendered": False, "snapshot_sha256": None, "screenshot_sha256": None}
    ledger["browser_render"] = [failed]
    assert emitter.decide(assessment, ledger)[0] == "PASS"
    ledger["browser_render"] = [{**failed, "screenshot_sha256": "d" * 64}]
    assert emitter.decide(assessment, ledger)[0] == "FAIL"
    ledger["browser_render"] = [{**failed, "snapshot_sha256": "c" * 64}]
    assert emitter.decide(assessment, ledger)[0] == "FAIL"
    ledger["browser_render"] = []
    ledger["stopped"] = {"reason": "429", "attempt_count": 0}
    assert emitter.decide(assessment, ledger)[0] == "FAIL"

    draft_dir, draft_hash = _verified_draft(doc_emit, tmp_path, write_json, capsys)
    for invalid in (
        {"findings": [{"id": "f", "severity": "HIGH", "loc": "draft", "reason": "missing", "criterion": "CL-1"}]},
        {"observation_completeness": {**assessment["observation_completeness"], "silent_gaps": None}},
        {"gate_results": {**assessment["gate_results"], "mermaid_validate": {"status": "pass", "exit_code": 2}}},
        {"recount": {**assessment["recount"], "orphan_count": False}},
    ):
        candidate = write_json(tmp_path / "assessment.json", {**assessment, **invalid})
        out_dir = tmp_path / "verdict"
        assert emitter.main(["--assessment", str(candidate), "--draft-hash", draft_hash, "--draft-dir", draft_dir,
                             "--out-dir", str(out_dir)]) == 2
        assert not out_dir.exists()


def test_verdict_refuses_empty_or_relative_out_dir(tmp_path, write_json, emitter, doc_emit, capsys, monkeypatch):
    # ESB_VERDICT_DIR が空のまま --out-dir "$ESB_VERDICT_DIR" を渡すと空文字になる。cwd へ書かずに exit 2。
    assessment = {
        "findings": [],
        "observation_completeness": {"silent_gaps": 0, "key_screen_gaps": 0, "reasoned_gaps": 0},
        "load_policy_result": {"within_budget": True, "concurrency_ok": True, "notes": "fixture"},
        "gate_results": {key: {"status": "pass", "exit_code": 0} for key in ("mermaid_validate", "doc_emit_check_screens")},
        "recount": {"orphan_count": 0, "agrees_with_gate": True, "observed_count": 0, "palette_count": 1},
        "reconstruction": {"top_level_missing": 0, "open_questions": 0, "scaffold_derivable": True},
    }
    candidate = tmp_path / "assessment.json"
    candidate.write_text(json.dumps(assessment), encoding="utf-8")
    draft_dir, draft_hash = _verified_draft(doc_emit, tmp_path, write_json, capsys)
    work = tmp_path / "cwd"
    work.mkdir()
    monkeypatch.chdir(work)
    base = ["--assessment", str(candidate), "--draft-hash", draft_hash, "--draft-dir", draft_dir]
    for out_dir in ("", ".esb-verdict"):
        assert emitter.main([*base, "--out-dir", out_dir]) == 2
    assert emitter.main(base) == 2
    assert list(work.iterdir()) == []


def test_verdict_reads_assessment_from_stdin_without_temp_file(tmp_path, write_json, emitter, doc_emit, capsys):
    import subprocess
    import sys

    assessment = _passing_assessment()
    assessment["reconstruction"]["scaffold_derivable"] = False
    draft_dir, draft_hash = _verified_draft(doc_emit, tmp_path, write_json, capsys)
    command = [sys.executable, "-I", emitter.__file__, "--assessment", "-", "--draft-hash", draft_hash,
               "--draft-dir", draft_dir, "--evaluated-at", "2026-12-15T00:00:00+09:00"]
    out_dir = tmp_path / "verdict"
    done = subprocess.run([*command, "--out-dir", str(out_dir)], input=json.dumps(assessment),
                          capture_output=True, text=True, check=False)
    assert done.returncode == 1, done.stderr
    receipt = json.loads((out_dir / f"{draft_hash}.verdict.json").read_text(encoding="utf-8"))
    assert receipt["verdict"] == "FAIL" and receipt["findings"] == []
    assert receipt["fail_reasons"] == ["最小スカフォールド骨子を追加ヒアリングなしで導出できない"]
    assert json.loads(done.stdout)["fail_reasons"] == receipt["fail_reasons"]
    assert receipt["fail_reasons"][0] in done.stderr
    assert sorted(path.name for path in tmp_path.iterdir()) == ["draft-src", "verdict"]

    broken_dir = tmp_path / "broken"
    done = subprocess.run([*command, "--out-dir", str(broken_dir)], input="{not json",
                          capture_output=True, text=True, check=False)
    assert done.returncode == 2 and "標準入力" in done.stderr
    assert not broken_dir.exists()


def _passing_assessment():
    return {
        "findings": [],
        "observation_completeness": {"silent_gaps": 0, "key_screen_gaps": 0, "reasoned_gaps": 0},
        "load_policy_result": {"within_budget": True, "concurrency_ok": True, "notes": "fixture"},
        "gate_results": {key: {"status": "pass", "exit_code": 0} for key in ("mermaid_validate", "doc_emit_check_screens")},
        "recount": {"orphan_count": 0, "agrees_with_gate": True, "observed_count": 1, "palette_count": 1},
        "reconstruction": {"top_level_missing": 0, "open_questions": 0, "scaffold_derivable": True},
    }


def test_verdict_explains_browser_record_mismatches_in_receipt(emitter):
    from jsonschema import Draft7Validator

    url = "https://example.com/"
    row = {"mode": "snapshot-offline", "url": url, "snapshot_sha256": "b" * 64,
           "screenshot_sha256": "e" * 64}
    ledger = {**_network_ledger(), "browser_render": [row]}
    mismatched_png = emitter.bind_screenshots(
        ledger, [{"screenshot_ref": "screens/home.png", "source_url": url}], {"screens/home.png": "a" * 64},
    )
    mismatched_snapshot = {**ledger, "browser_render": [{**row, "snapshot_sha256": "f" * 64}]}
    schema = Path(emitter.__file__).resolve().parents[1] / "schemas/verdict.schema.json"
    validator = Draft7Validator(json.loads(schema.read_text()))
    for invalid_ledger, reason in (
        (mismatched_png, "ブラウザ再描画元・スクリーンショットの取得記録を照合できません"),
        (mismatched_snapshot, "ブラウザ再描画元の取得記録を照合できません"),
    ):
        receipt = emitter.build_receipt(_passing_assessment(), "a" * 64, "2026-12-16T00:00:00+09:00", invalid_ledger)
        assert receipt["verdict"] == "FAIL" and receipt["findings"] == []
        assert receipt["fail_reasons"] == [reason]
        assert receipt["load_policy_result"]["notes"] == reason
        validator.validate(receipt)


@pytest.mark.parametrize(("changes", "reason"), [
    pytest.param({"min_interval_ms": 1000}, "取得台帳の最小間隔 1000ms が必要な 2000ms を下回っています",
                 id="minimum-interval"),
    pytest.param({"required_interval_ms": 1000}, "取得台帳の必要最小間隔が 2000ms 以上の整数ではありません",
                 id="required-interval"),
    pytest.param({"budget_reset_on_retry": True}, "再試行時に取得予算がリセットされる設定です", id="budget-reset"),
    pytest.param({"stopped": {"reason": "403", "attempt_count": 1}},
                 "403 による停止記録が最後の取得試行と一致しません", id="inconsistent-stop"),
])
def test_verdict_explains_network_policy_violation(emitter, changes, reason):
    ledger = {**_network_ledger(), **changes}
    receipt = emitter.build_receipt(_passing_assessment(), "a" * 64, "2026-12-16T00:00:00+09:00", ledger)
    assert receipt["verdict"] == "FAIL"
    assert receipt["fail_reasons"] == [reason]
    assert receipt["load_policy_result"]["notes"] == reason


@pytest.mark.parametrize("status", [403, 429])
def test_verdict_explains_missing_or_ignored_stop(emitter, status):
    ledger = _network_ledger()
    first = ledger["network_attempts"][0]
    first["status"] = status
    assert emitter.decide(_passing_assessment(), ledger) == ("FAIL", [f"{status} 後の停止記録がありません"])

    ledger["stopped"] = {"reason": str(status), "attempt_count": 1}
    assert emitter.decide(_passing_assessment(), ledger) == ("PASS", [])

    ledger["network_attempts"].append({**first, "status": 200, "started_ms": 3000, "ended_ms": 3030})
    assert emitter.decide(_passing_assessment(), ledger) == ("FAIL", [f"{status} 後の停止が必要な状態で取得を続けています"])

    del ledger["stopped"]
    ledger["network_requests"] = 2
    ledger["consumed_this_run"] = ledger["cumulative"] = {"requests": 2, "bytes": 24, "pages": 2}
    ledger["remaining_after"] = {"requests": 0, "bytes": 0, "pages": 0}
    assert emitter.audit_network(ledger) == {
        "within_budget": True,
        "concurrency_ok": False,
        "notes": f"{status} 後の停止が必要な状態で取得を続けています",
    }
    if status == 429:
        first["retry_after_ms"] = 2500
        assert emitter.decide(_passing_assessment(), ledger) == ("PASS", [])


def test_verdict_refuses_url_in_assessment_without_receipt(tmp_path, write_json, emitter, doc_emit, capsys):
    """assessment の文字列に http(s):// があれば exit 2 で理由を出し、receipt を書かない。"""
    url = "https" + "://example.com/"
    draft_dir, draft_hash = _verified_draft(doc_emit, tmp_path, write_json, capsys)
    for polluted in (
        {"findings": [{"id": "f", "severity": "low", "loc": url, "reason": "loc に URL", "criterion": "CL-1"}]},
        {"load_policy_result": {"within_budget": True, "concurrency_ok": True, "notes": f"origin {url}"}},
        {"gate_results": {"mermaid_validate": {"status": "pass", "exit_code": 0},
                          "doc_emit_check_screens": {"status": "fail", "exit_code": 1,
                                                     "violations": ["HTTP" + "://example.com 未捕捉"]}}},
    ):
        candidate = write_json(tmp_path / "assessment.json", {**_passing_assessment(), **polluted})
        out_dir = tmp_path / "verdict"
        assert emitter.main(["--assessment", str(candidate), "--draft-hash", draft_hash, "--draft-dir", draft_dir,
                             "--out-dir", str(out_dir)]) == 2
        assert "http(s)://" in capsys.readouterr().err
        assert not out_dir.exists()


def test_verdict_refuses_to_overwrite_existing_receipt(tmp_path, write_json, emitter, doc_emit, capsys):
    """同じ draft_hash の receipt が既にあれば exit 2 で拒否し、既存 receipt を書き換えない。"""
    out_dir = tmp_path / "verdict"
    draft_dir, draft_hash = _verified_draft(doc_emit, tmp_path, write_json, capsys)
    args = ["--draft-hash", draft_hash, "--draft-dir", draft_dir, "--out-dir", str(out_dir),
            "--evaluated-at", "2026-12-15T00:00:00+09:00"]
    passing = write_json(tmp_path / "pass.json", _passing_assessment())
    assert emitter.main(["--assessment", str(passing), *args]) == 0
    receipt = out_dir / f"{draft_hash}.verdict.json"
    original = receipt.read_bytes()
    capsys.readouterr()
    failing = write_json(tmp_path / "fail.json", {**_passing_assessment(), "reconstruction": {
        "top_level_missing": 1, "open_questions": 0, "scaffold_derivable": False}})
    assert emitter.main(["--assessment", str(failing), *args]) == 2
    assert "receipt が既にある" in capsys.readouterr().err
    assert receipt.read_bytes() == original


def test_verdict_key_screen_source_absent_is_explicit_not_zero(tmp_path, write_json, emitter, doc_emit, capsys):
    """鍵画面の出所が無い draft は key_screen_gaps=null と CL-2 finding で示し、0 とは数えない。"""
    from jsonschema import Draft7Validator

    schema = json.loads((Path(emitter.__file__).resolve().parents[1] / "schemas/verdict.schema.json").read_text())
    absent = {**_passing_assessment(), "observation_completeness": {
        "silent_gaps": 0, "key_screen_gaps": None, "reasoned_gaps": 0}}
    out_dir = tmp_path / "verdict"
    draft_dir, draft_hash = _verified_draft(doc_emit, tmp_path, write_json, capsys)
    args = ["--draft-hash", draft_hash, "--draft-dir", draft_dir, "--out-dir", str(out_dir)]
    # 出所不在を示す CL-2 finding が無い null は構造違反。
    assert emitter.main(["--assessment", str(write_json(tmp_path / "silent.json", absent)), *args]) == 2
    assert not out_dir.exists()
    # 別の画面についての CL-2 finding だけでは、出所不在を示したことにならない。
    other = {**absent, "findings": [{"id": "screen-gap", "severity": "medium", "loc": "blueprint.json#/screens/0",
                                     "reason": "home の rendered DOM が欠ける", "criterion": "CL-2"}]}
    assert emitter.main(["--assessment", str(write_json(tmp_path / "other.json", other)), *args]) == 2
    assert not out_dir.exists()
    absent["findings"] = [{"id": "key-screen-source", "severity": "medium", "loc": "blueprint.json#/site_inventory",
                           "reason": "鍵画面の出所 site_inventory.key_screens が無く鍵画面 gap を数えられない",
                           "criterion": "CL-2"}]
    receipt = emitter.build_receipt(absent, draft_hash, "2026-12-15T00:00:00+09:00", _network_ledger())
    Draft7Validator(schema).validate(receipt)
    assert receipt["observation_completeness"]["key_screen_gaps"] is None
    # null は 0 と記録しないが、それだけでは PASS を止めない (出所不在は medium の CL-2 finding に残る)。
    assert emitter.decide(absent, _network_ledger()) == ("PASS", [])
    # screenshot_budget_ok は廃止したので余分なキーとして拒む。
    legacy = {**_passing_assessment(), "load_policy_result": {
        "within_budget": True, "concurrency_ok": True, "notes": "fixture", "screenshot_budget_ok": True}}
    assert emitter.main(["--assessment", str(write_json(tmp_path / "legacy.json", legacy)), *args]) == 2


def extraction_fixture():
    diagrams = {
        "system_overview": "%% blueprint-diagram: system-architecture\nflowchart LR\nA[Web] --> B[API]",
        "fact_inference_layers": "%% blueprint-diagram: fact-inference-layers\nflowchart TB\nA[Fact] --> B[Inference]",
        "screen_flow": "%% blueprint-diagram: screen-flow\nstateDiagram-v2\n[*] --> Home",
        "data_flow_sequence": "sequenceDiagram\nUser->>API: GET\nAPI-->>User: 200",
        "data_model": "erDiagram\nUSER ||--o{ ORDER : places",
    }
    gap = {"kind": "observation_gap", "observation_status": "not_observed", "reason": "fixture unavailable"}
    confidence = {"level": "medium", "rationale": "fixture evidence"}

    def inference(claim):
        return {"kind": "inference", "claim": claim, "evidence_refs": ["hero"], "confidence": confidence}

    return {
        "metadata": {
            "canonical_url": "https://example.com/",
            "observation_snapshot_id": "snap-1",
            "schema_version": "1.0.0",
            "target_name": "Fixture",
            "document_brand": {
                "theme_color_meta": "#112233",
                "favicon_dominant_colors": ["#112233"],
                "root_background": "#ffffff",
                "color_scheme_support": ["light"],
            },
            "prompt_contract": {
                "names_must_appear_in_prompt": True,
                "required_sections": [
                    "Observations", "Lens — Fixture Expert", "Cross-lens conflicts",
                    "Neutral synthesis", "Confidence and gaps",
                ],
                "guard_rules": ["Do not invent observations"],
            },
        },
        "source": {"canonical_url": "https://example.com/"},
        "snapshot": {"observation_snapshot_id": "snap-1"},
        "schema_version": "1.0.0",
        "essence": {
            "core_problem_jtbd": inference("core problem"),
            "target_audience": inference("target audience"),
            "value_proposition": inference("value proposition"),
            "key_messages": inference("key messages"),
            "tone_voice": inference("tone"),
            "positioning_differentiation": inference("positioning"),
        },
        "mermaid_refs": list(diagrams),
        "content": {
            "per_screen_verbatim_copy": {"home": "person@example.com"},
            "headings_outline": ["Fixture"],
            "cta_inventory": ["Start"],
            "meta_seo_og": {},
            "structured_data": [],
            "locales": ["en"],
        },
        "tech_stack": {
            "signals": {
                "meta_generator": None, "response_headers": {}, "bundle_script_src_paths": [],
                "third_party_request_domains": [], "cookie_names": [],
            },
            "identified": [],
        },
        "nonfunctional_baseline": {
            "transfer_bytes_by_type": {"document": 100}, "request_count": 1,
            "cache_policy": "fixture", "compression": "none", "image_formats": ["png"],
            "security_headers": {"csp": "default-src 'self'"},
            "observed_scope": "single fixture visit",
        },
        "feature_map": {"per_screen_affordances": [{"screen_ref": "home", "ctas": ["Start"]}]},
        "user_journeys": [{
            "task": "start", "steps": [{"screen_ref": "home", "action": "select Start"}],
            "evidence_refs": ["hero"], "confidence": confidence,
        }],
        "security_design": {
            "auth_method": inference("unknown auth"), "session_mgmt": inference("cookie session"),
            "csrf_xss": inference("standard controls"), "csp_eval": inference("restrictive CSP"),
            "attack_surface": inference("public form"), "adopt_avoid_practices": inference("adopt CSP"),
        },
        "delivery_topology": {
            "cdn_edge_origin": "edge front",
            "rendering": "static",
            "cache_tiers": "browser and edge cache",
            "evidence_refs": ["hero"],
            "confidence": confidence,
        },
        "cwv_field_sample": {
            "lcp": {"value_ms": 1800}, "cls": {"value": 0.02},
            "inp": {"value_ms": 100}, "ttfb": {"value_ms": 250},
            "scope_note": "single fixture visit",
        },
        "compliance_surfaces": {
            "privacy_policy": {
                "present": True, "url": "https://example.com/privacy", "structure_summary": "policy sections",
            },
            "terms": {
                "present": True, "url": "https://example.com/terms", "structure_summary": "terms sections",
            },
            "tokushoho": {
                "present": True, "url": "https://example.com/tokushoho", "structure_summary": "seller disclosures",
            },
            "cookie_banner_cmp": {"present": True, "url": "https://example.com/cookies", "structure_summary": "accept/reject"},
        },
        "screens": [{
            "screen_id": "home",
            "source_url": "https://example.com/",
            "observation_status": "observed",
            "captured_at": "2026-01-01T00:00:00Z",
            "viewport": {
                "width": 800, "height": 600, "dpr": 1, "scroll_x": 0, "scroll_y": 0,
                "color_scheme": "light", "reduced_motion": False, "locale": "en",
            },
            "coverage": {
                "screen_regions_total": 1, "regions_extracted": 1,
                "elements_targeted": 1, "elements_extracted": 1, "fields_not_observed": 9,
            },
            "screenshot_ref": "screens/home.png",
            "annotated_screenshot_ref": "screens/home-annotated.png",
            "layout_overlay_ref": "overlays/home.layout-overlay.svg",
            "visual_formation_tree": {
                "element_id": "hero",
                "reading_order": 1,
                "identity": {"element_id": "hero", "role": "heading person@example.com"},
                "geometry": {"observation_status": "observed", "bounding_box_px": [10, 20, 300, 100]},
                "layout": {"observation_status": "observed", "display": "block"},
                "paint": {"observation_status": "observed", "foreground_color": "#112233"},
                "typography": dict(gap), "media": dict(gap), "effects": dict(gap),
                "pseudo_elements": dict(gap), "state": dict(gap), "motion": dict(gap),
                "responsive": dict(gap), "a11y": dict(gap), "tokens": dict(gap),
            },
        }],
        "design_tokens": {
            "palette": [{
                "role": "foreground", "value": "#112233", "canonical_hex8": "#112233ff",
                "gamut": "srgb", "usage_count": 1,
            }],
            "type_scale": [12, 16], "spacing_scale": [4, 8], "radius_scale": [4],
            "shadow_elevation_scale": [1], "breakpoints": [800], "z_layers": [1],
            "theme_variants": [{"theme": "light"}],
        },
        "site_inventory": {
            "crawl_mode": "single",
            "discovered_urls": ["https://example.com/"],
            "in_scope": ["https://example.com/"],
            "extracted": ["https://example.com/"],
            "excluded": [],
            "coverage": {"discovered": 1, "extracted": 1, "pending": 0, "excluded": 0},
            "layout_template_dedup": {"unique_templates": 1, "screenshots_saved": 0},
        },
        "request_ledger": {},
    }


def test_doc_emit_cli_and_generated_contract(doc_emit, tmp_path, write_json, capsys):
    out = tmp_path / "out"
    (out / "screens").mkdir(parents=True)
    (out / "screens" / "home.png").write_bytes(b"png")
    (out / "screens" / "home-annotated.png").write_bytes(b"annotated")
    extraction = write_json(tmp_path / "extraction.json", extraction_fixture())
    ledger = write_json(tmp_path / "ledger.json", {"https://example.com": {"requests": 1}})

    rc = doc_emit.main([
        "--extraction", str(extraction), "--out-dir", str(out),
        "--request-ledger", str(ledger),
    ])
    result = json.loads(capsys.readouterr().out)
    assert rc == 0 and result["status"] == "ok"
    # 外部公開 sink は持たず、ローカル成果物のみ (local_draft) を出す。
    assert "notion" not in json.dumps(result)
    assert all((out / name).is_file() for name in doc_emit.CHAPTERS)
    blueprint = json.loads((out / "blueprint.json").read_text())
    assert "person@example.com" not in json.dumps(blueprint["content"])
    layout = json.loads((out / "layout" / "home.layout.json").read_text())
    assert "person@example.com" not in json.dumps(layout)
    assert blueprint["request_ledger"] == {"https://example.com": {"requests": 1}}
    sink_status = json.loads((out / "sink-status.json").read_text())
    assert set(sink_status["sinks"]) == {"local_draft"}
    assert doc_emit.main(["--verify-draft", str(out)]) == 0
    assert capsys.readouterr().out.strip() == sink_status["draft_hash"]
    assert doc_emit.main(["--verify-draft", str(out), "--with-blueprint"]) == 0
    verified = json.loads(capsys.readouterr().out)
    assert verified["blueprint"] == blueprint
    assert verified["blueprint"]["feature_map"]["per_screen_affordances"] == [{"screen_ref": "home", "ctas": ["Start"]}]
    inferred = verified["blueprint"]["essence"]["core_problem_jtbd"]
    assert inferred["kind"] == "inference" and inferred["evidence_refs"] == ["hero"]
    assert inferred["confidence"]["level"] == "medium"
    assert verified["draft_hash"] == sink_status["draft_hash"]
    assert "screens/home.png" in verified["visual_files"]
    recommendations = write_json(tmp_path / "recommendations.json", {"recommendations": [{
        "kind": "inference", "category": "adopt", "claim": "fixture", "own_context_ref": "fixture",
        "confidence": {"level": "high", "rationale": "fixture"}, "evidence_refs": ["metadata"],
    }]})
    check = ["--check-apply", str(recommendations), "--blueprint", str(out / "blueprint.json"),
             "--expected-draft-hash", verified["draft_hash"]]
    assert doc_emit.main(check) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "pass"
    write_json(out / "blueprint.json", {**blueprint, "unreviewed_change": True})
    assert doc_emit.main(check) == 2
    write_json(out / "blueprint.json", blueprint)
    capsys.readouterr()



    assert doc_emit.main(["--check-screens", "--extraction", str(out / "blueprint.json"), "--out-dir", str(out)]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "pass"
    # annotated は入力の参照ではなく、C11 が draft 内 screenshot を下敷きに書いた SVG を指す。
    assert blueprint["screens"][0]["annotated_screenshot_ref"] == "overlays/home.annotated.svg"
    annotated = (out / "overlays" / "home.annotated.svg").read_text()
    assert 'href="../screens/home.png"' in annotated and 'data-annotation="1"' in annotated
    for name in ("blueprint.json", "00-overview.md", "design-tokens.json", "site-coverage-manifest.json",
                 "layout/home.layout.json", "screens/home.png", "overlays/home.annotated.svg"):
        artifact = out / name
        original = artifact.read_bytes()
        if name.endswith(".json"):
            write_json(artifact, {**json.loads(original), "unreviewed_change": True})
        else:
            artifact.write_bytes(original + b"unreviewed change\n")
        assert doc_emit.main(["--verify-draft", str(out)]) == 2
        assert not capsys.readouterr().out
        artifact.write_bytes(original)


def test_doc_emit_empty_screens_is_normal(doc_emit, tmp_path, write_json, capsys):
    """browser 不使用の既定: screens[] 空 (screenshot は observation_gap) でも emit/check が通る。"""
    out = tmp_path / "out"
    out.mkdir()
    fixture = extraction_fixture()
    fixture["screens"] = []
    extraction = write_json(tmp_path / "extraction.json", fixture)
    ledger = write_json(tmp_path / "ledger.json", {"https://example.com": {"requests": 1}})
    rc = doc_emit.main(["--extraction", str(extraction), "--out-dir", str(out), "--request-ledger", str(ledger)])
    assert rc == 0 and json.loads(capsys.readouterr().out)["status"] == "ok"
    # 空 screens[] は screenshot completeness violation を出さない (browser 不使用の正常状態)
    assert doc_emit.main(["--check-screens", "--extraction", str(out / "blueprint.json"), "--out-dir", str(out)]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "pass"


def test_doc_emit_apply_gate_and_failure_paths(doc_emit, tmp_path, write_json, capsys):
    blueprint = write_json(tmp_path / "blueprint.json", {"anchors": ["hero"]})
    valid = write_json(tmp_path / "valid.json", [{
        "kind": "inference", "category": "adopt", "claim": "Use it",
        "own_context_ref": "our-system", "confidence": {"level": "high", "rationale": "observed"},
        "evidence_refs": ["hero"],
    }])
    assert doc_emit.main(["--check-apply", str(valid), "--blueprint", str(blueprint)]) == 0
    capsys.readouterr()
    invalid = write_json(tmp_path / "invalid.json", [{"kind": "fact", "category": "copy", "evidence_refs": ["missing"]}])
    assert doc_emit.main(["--check-apply", str(invalid), "--blueprint", str(blueprint)]) == 1
    assert "anchor 解決率" in capsys.readouterr().err
    assert doc_emit.main([]) == 2


def test_doc_emit_screen_violations(doc_emit, tmp_path):
    bad = extraction_fixture()
    bad["screens"][0]["visual_formation_tree"]["geometry"]["bounding_box_px"] = [-1, 0, 0, 2]
    bad["screens"][0]["visual_formation_tree"]["paint"]["foreground_color"] = "rgb(255, 0, 0)"
    bad["site_inventory"]["coverage"]["pending"] = 1
    violations = doc_emit.check_screens(bad, tmp_path)
    assert any("座標範囲が不正" in v for v in violations)
    assert any("palette 孤児" in v for v in violations)
    assert any("coverage 算術不整合" in v for v in violations)


def test_doc_emit_key_screens_read_from_schema_location(doc_emit, tmp_path, write_json, capsys):
    """鍵画面は schema に実在する site_inventory.key_screens から読み、screens[] に observed で無ければ違反にする。"""
    out = tmp_path / "out"
    (out / "screens").mkdir(parents=True)
    (out / "screens" / "home.png").write_bytes(b"png")
    (out / "screens" / "home-annotated.png").write_bytes(b"annotated")
    ledger = write_json(tmp_path / "ledger.json", {"https://example.com": {"requests": 1}})
    fixture = extraction_fixture()
    fixture["site_inventory"]["key_screens"] = ["home"]
    emit = ["--out-dir", str(out), "--request-ledger", str(ledger), "--extraction"]
    # schema が持てる所在なので、emit の schema parity と C11 を通る。
    assert doc_emit.main([*emit, str(write_json(tmp_path / "declared.json", fixture))]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "ok"
    # top-level key_screens は schema が許さないので、emit が schema parity で止まる。
    legacy = {**extraction_fixture(), "key_screens": ["home"]}
    assert doc_emit.main([*emit, str(write_json(tmp_path / "legacy.json", legacy))]) == 1
    assert json.loads(capsys.readouterr().out)["stage"] == "schema-parity"

    def key_gaps(extraction):
        return [v for v in doc_emit.check_screens(extraction, out) if v.startswith("鍵画面")]

    assert key_gaps(legacy) == []
    fixture["site_inventory"]["key_screens"] = ["home", "checkout"]
    assert key_gaps(fixture) == ["鍵画面 checkout が観測捕捉されていない (key-screen gap → C9 FAIL)"]
    fixture["site_inventory"]["key_screens"] = ["home"]
    fixture["screens"][0].update(observation_status="blocked", reason="budget exhausted")
    assert key_gaps(fixture) == ["鍵画面 home が観測捕捉されていない (key-screen gap → C9 FAIL)"]
    # screens[] 空 (どの画面も C15 で取れなかった) は捕捉を求めず、鍵画面ごとの数え方を C02 に残す。
    absent = extraction_fixture()
    absent["screens"] = []
    absent["site_inventory"]["key_screens"] = ["home"]
    assert key_gaps(absent) == []
    absent["site_inventory"]["key_screens"] = "home"
    assert any("site_inventory.key_screens が screen_id 文字列の配列でない" in v
               for v in doc_emit.check_screens(absent, out))


PNG = b"\x89PNG\r\n\x1a\n" + b"fixture"


def _render_entry(url, status, *, cause=None, rendered=False, screenshot=False, requested=False):
    return {"url": url, "status": status, "cause": cause, "rendered": rendered,
            "screenshot": screenshot, "screenshot_requested": requested, "elapsed_ms": 1,
            "mode": "snapshot-offline"}


def test_doc_emit_copies_c15_screenshot_and_writes_annotated_svg(doc_emit, tmp_path, write_json, capsys):
    """C03 が指す run-dir 側の C15 screenshot を C11 が draft 内へ写し、annotated SVG を書いて焼き戻す。"""
    shot = tmp_path / "run" / "render" / "home" / "rendered" / "example_com.screenshot.png"
    shot.parent.mkdir(parents=True)
    shot.write_bytes(PNG)
    fixture = extraction_fixture()
    screen = fixture["screens"][0]
    screen["screenshot_ref"] = str(shot)
    del screen["annotated_screenshot_ref"], screen["layout_overlay_ref"]  # C03 は書かない
    out = tmp_path / "out"
    ledger = write_json(tmp_path / "ledger.json", {})
    assert doc_emit.main(["--extraction", str(write_json(tmp_path / "x.json", fixture)), "--out-dir", str(out),
                          "--request-ledger", str(ledger)]) == 0
    result = json.loads(capsys.readouterr().out)
    blueprint = json.loads((out / "blueprint.json").read_text())
    emitted = blueprint["screens"][0]
    assert emitted["screenshot_ref"] == "screens/home.screenshot.png"
    assert (out / "screens" / "home.screenshot.png").read_bytes() == PNG
    assert emitted["annotated_screenshot_ref"] == "overlays/home.annotated.svg"
    assert 'href="../screens/home.screenshot.png"' in (out / "overlays" / "home.annotated.svg").read_text()
    assert {"screens/home.screenshot.png", "overlays/home.annotated.svg"} <= set(result["generated_paths"])
    assert doc_emit.main(["--verify-draft", str(out)]) == 0
    capsys.readouterr()
    assert doc_emit.main(["--check-screens", "--extraction", str(out / "blueprint.json"), "--out-dir", str(out)]) == 0
    capsys.readouterr()

    # run-dir が draft の中にあるときは写さず、絶対 path の参照を draft からの相対参照に直して href を閉じる。
    inner = tmp_path / "nested"
    inner_shot = inner / "run" / "render" / "home" / "rendered" / "example_com.screenshot.png"
    inner_shot.parent.mkdir(parents=True)
    inner_shot.write_bytes(PNG)
    nested = extraction_fixture()
    nested["screens"][0]["screenshot_ref"] = str(inner_shot)
    del nested["screens"][0]["annotated_screenshot_ref"], nested["screens"][0]["layout_overlay_ref"]
    assert doc_emit.main(["--extraction", str(write_json(tmp_path / "n.json", nested)), "--out-dir", str(inner),
                          "--request-ledger", str(ledger)]) == 0
    nested_result = json.loads(capsys.readouterr().out)
    nested_screen = json.loads((inner / "blueprint.json").read_text())["screens"][0]
    assert nested_screen["screenshot_ref"] == "run/render/home/rendered/example_com.screenshot.png"
    assert 'href="../run/render/home/rendered/example_com.screenshot.png"' in (
        inner / "overlays" / "home.annotated.svg").read_text()
    assert not (inner / "screens" / "home.screenshot.png").exists()
    assert nested_screen["screenshot_ref"] not in nested_result["generated_paths"]
    assert doc_emit.main(["--verify-draft", str(inner)]) == 0
    capsys.readouterr()

    # draft 外の PNG でないファイルは写さず、draft の外を指す参照として検査で止める。
    secret = tmp_path / "secret.txt"
    secret.write_text("not an image")
    other = extraction_fixture()
    other["screens"][0]["screenshot_ref"] = str(secret)
    other_out = tmp_path / "other"
    assert doc_emit._place_screenshot(other["screens"][0], other_out) is None
    assert not (other_out / "screens").exists()
    assert any("screenshot_ref が draft の外を指す" in v for v in doc_emit.check_screens(other, other_out))


def test_doc_emit_render_gaps_corroborated_by_browser_render(doc_emit, tmp_path, write_json, capsys):
    """C15 を試して取れなかったと browser_render[] が裏付ける画面だけ、鍵画面の欠落から外す。"""
    out = tmp_path / "out"
    (out / "screens").mkdir(parents=True)
    (out / "screens" / "home.png").write_bytes(b"png")
    (out / "screens" / "home-annotated.png").write_bytes(b"annotated")
    checkout, search = "https://example.com/checkout", "https://example.com/search"
    fixture = extraction_fixture()
    fixture["site_inventory"]["key_screens"] = ["home", "checkout", "search"]
    fixture["site_inventory"]["render_gaps"] = [
        {"screen_id": "checkout", "url": checkout, "reason": "browser-unavailable", "cause": "timeout"},
        {"screen_id": "search", "url": search, "reason": "screenshot-failed"},
    ]
    ledger = {"browser_render": [
        _render_entry(checkout, "browser-unavailable", cause="timeout"),
        _render_entry(search, "ok", rendered=True, screenshot=False, requested=True),
    ]}

    def violations(extraction, led=ledger):
        return [v for v in doc_emit.check_screens(extraction, out, led)
                if v.startswith("鍵画面") or "render_gaps" in v]

    # 一部の画面だけ取れた混在の run でも、裏付けのある取れなかった画面は欠落に数えない。
    assert violations(fixture) == []
    emit = ["--out-dir", str(out), "--request-ledger", str(write_json(tmp_path / "ledger.json", ledger))]
    assert doc_emit.main([*emit, "--extraction", str(write_json(tmp_path / "x.json", fixture))]) == 0
    capsys.readouterr()
    # 出力済み draft の検査は blueprint.json が持つ request_ledger で突き合わせる。
    assert doc_emit.main(["--check-screens", "--extraction", str(out / "blueprint.json"), "--out-dir", str(out)]) == 0
    capsys.readouterr()

    # 記録が無い・最後の試みが成功している・screenshot を頼んでいない、は裏付けにならない。
    unbacked = {"browser_render": [
        _render_entry(checkout, "browser-unavailable", cause="timeout"), _render_entry(checkout, "ok", rendered=True),
        _render_entry(search, "ok", rendered=True, screenshot=False, requested=False),
    ]}
    found = violations(fixture, unbacked)
    assert "鍵画面 checkout が観測捕捉されていない (key-screen gap → C9 FAIL)" in found
    assert "鍵画面 search が観測捕捉されていない (key-screen gap → C9 FAIL)" in found
    assert sum("最後の browser_render[] 記録と合わない" in v for v in found) == 2
    assert any("browser_render[] の記録が無い" in v for v in violations(fixture, {}))
    wrong_cause = {"browser_render": [_render_entry(checkout, "browser-unavailable", cause="binary-not-found"),
                                      ledger["browser_render"][1]]}
    assert any("checkout" in v and "合わない" in v for v in violations(fixture, wrong_cause))

    # screens[] で観測済みの画面を render_gaps にも載せると食い違いとして止める。
    both = json.loads(json.dumps(fixture))
    both["site_inventory"]["render_gaps"].append(
        {"screen_id": "home", "url": "https://example.com/", "reason": "browser-unavailable", "cause": "timeout"})
    led = {"browser_render": [*ledger["browser_render"],
                              _render_entry("https://example.com/", "browser-unavailable", cause="timeout")]}
    assert any("render_gaps にも載っている" in v for v in violations(both, led))

    # 形の崩れた記録は読めないものとして止める (exit 1・2 や未試行は載せない)。
    for bad_items, needle in (
        ("checkout", "配列でない"),
        ([{"screen_id": "checkout", "url": checkout, "reason": "error"}], "reason が"),
        ([{"screen_id": "checkout", "url": checkout, "reason": "browser-unavailable"}], "cause が"),
        ([{"url": checkout, "reason": "screenshot-failed"}], "screen_id と url"),
    ):
        broken = json.loads(json.dumps(fixture))
        broken["site_inventory"]["render_gaps"] = bad_items
        assert any(needle in v for v in violations(broken)), needle
    schema_bad = json.loads(json.dumps(fixture))
    schema_bad["site_inventory"]["render_gaps"][1]["cause"] = "timeout"  # screenshot-failed は cause を持たない
    assert doc_emit.main([*emit, "--extraction", str(write_json(tmp_path / "bad.json", schema_bad))]) == 1
    assert json.loads(capsys.readouterr().out)["stage"] == "schema-parity"


def test_doc_emit_nonvisual_helper_failure_branches(doc_emit):
    assert doc_emit._present_or_gap({
        "kind": "observation_gap", "observation_status": "not_observed", "reason": "not captured",
    })
    assert not doc_emit._present_or_gap("  ")

    confidence_violations = doc_emit._check_confidence_and_refs({
        "kind": "fact", "lane": "fact", "evidence_refs": ["only-one"],
        "confidence": {"level": "high", "rationale": "observed"},
    }, "sample")
    assert any("inference lane" in item for item in confidence_violations)
    assert any("inference 必須" in item for item in confidence_violations)
    assert any("2件以上" in item for item in confidence_violations)
    assert any("evidence_refs" in item for item in doc_emit._check_confidence_and_refs({}, "empty"))
    assert any("rationale" in item for item in doc_emit._check_confidence_and_refs({
        "evidence_refs": ["a"], "confidence": {"level": "medium", "rationale": ""},
    }, "empty-rationale"))

    fact_violations = doc_emit._check_fact_lane({
        "lane": "inference", "kind": "unexpected", "nested": [{"kind": "inference"}],
    }, "facts")
    assert any("inference が混入" in item for item in fact_violations)
    assert any("fact|observation_gap" in item for item in fact_violations)

    assert doc_emit._check_prompt_contract(None)
    prompt_violations = doc_emit._check_prompt_contract({"analyzer": {
        "names_must_appear_in_prompt": False,
        "required_sections": ["Observations"],
        "guard_rules": [],
    }})
    assert any("names_must_appear" in item for item in prompt_violations)
    assert any("欠落" in item for item in prompt_violations)
    assert any("実名 Lens" in item for item in prompt_violations)
    assert any("guard_rules" in item for item in prompt_violations)
    assert any("object でない" in item for item in doc_emit._check_prompt_contract({"analyzer": "bad"}))


def test_doc_emit_nonvisual_contract_aggregates_violations(doc_emit):
    broken = extraction_fixture()
    broken["metadata"].pop("document_brand")
    broken["metadata"]["prompt_contract"] = {}
    broken.pop("content")
    broken["tech_stack"] = {"signals": {}, "identified": "not-a-list"}
    broken["user_journeys"] = ["not-an-object"]
    broken["essence"].pop("target_audience")
    broken["nonfunctional_baseline"].pop("observed_scope")

    violations = doc_emit.check_nonvisual_contract(broken)
    assert any("document_brand" in item for item in violations)
    assert any("prompt_contract" in item for item in violations)
    assert any("content 章" in item for item in violations)
    assert any("tech_stack.signals" in item for item in violations)
    assert any("user_journeys[0]" in item for item in violations)
    assert any("essence.target_audience" in item for item in violations)
    assert any("observed_scope" in item for item in violations)
    assert doc_emit.check_nonvisual_contract({}) == ["metadata が欠落/非object (chapter parity violation)"]


def test_doc_emit_color_tree_and_geometry_helpers(doc_emit):
    screen = {"layout": [{
        "identity": {"element_id": "parent", "parent_id": "root"},
        "reading_order": 2,
        "geometry": {"bounding_box_px": {"x": 1, "y": 2, "width": 3, "height": 4}},
        "children": [{
            "element_id": "child", "parent_id": "parent", "reading_order": 1,
            "geometry": {"bounding_box_px": [5, 6, 7, 8]},
        }],
    }, {"reading_order": 0}]}
    nodes = doc_emit._nodes(screen)
    assert [doc_emit._element_id(node) for node in nodes] == ["parent", "child"]
    assert doc_emit._parent_id(nodes[0]) == "root"
    assert doc_emit._parent_id(nodes[1]) == "parent"
    assert doc_emit._bbox(nodes[0]) == [1.0, 2.0, 3.0, 4.0]
    assert doc_emit._bbox(nodes[1]) == [5.0, 6.0, 7.0, 8.0]
    assert doc_emit._bbox({"bounding_box_px": ["bad", 0, 1, 2]}) is None
    assert doc_emit._bbox({}) is None
    assert [item["element_id"] for item in doc_emit._numbered_elements(screen)] == ["child", "parent"]

    assert doc_emit._canonical_color({"observation_status": "blocked"}) is None
    assert doc_emit._canonical_color({"value": "#abc"}) == "#aabbccff"
    assert doc_emit._canonical_color("#abcd") == "#aabbccdd"
    assert doc_emit._canonical_color("rgba(1, 2, 3, 50%)") == "#01020380"
    assert doc_emit._canonical_color("rgb(bad, 2, 3)") == "rgb(bad, 2, 3)"
    assert doc_emit._canonical_color("transparent") is None
    assert doc_emit._canonical_color(1) is None

    observed = doc_emit._observed_colors({
        "paint": {
            "foreground_color": "#abc",
            "border_width_style_color": {"color": "#123456"},
            "box_shadow": [{"color": "rgba(1, 2, 3, 0.5)"}],
            "text_shadow": {"color": "#0008"},
        },
        "typography": {"color": "red"},
    })
    assert {"#aabbccff", "#123456ff", "#01020380", "#00000088", "red"} <= observed
    palette = doc_emit._palette_tokens({
        "palette": ["#abc", {"value": "#123456"}],
        "theme_variants": [{"colors": ["#0008", {"canonical_hex8": "#01020380"}]}],
    })
    assert palette == {"#aabbccff", "#123456ff", "#00000088", "#01020380"}


def test_doc_emit_visual_envelope_failure_matrix(doc_emit):
    assert doc_emit._has_observed_payload(None) is False
    assert doc_emit._has_observed_payload("") is False
    assert doc_emit._has_observed_payload(1) is True
    assert doc_emit._has_observed_payload([]) is False
    assert doc_emit._has_observed_payload(object()) is True
    assert doc_emit._has_observed_payload({"reason": "gap only"}) is False
    assert doc_emit._has_observed_payload({"value": 1}) is True

    entries, malformed = doc_emit._visual_node_entries({
        "layout": [{"identity": {"element_id": "a"}, "children": "bad"}, 42],
    })
    assert len(entries) == 1
    assert len(malformed) == 2

    node = {"element_id": "matrix"}
    for category in doc_emit.VISUAL_FORMATION_CATEGORIES:
        node[category] = {"value": "observed"}
    node.pop("geometry")
    node["layout"] = {"kind": "fact", "observation_status": "not_observed", "reason": "blocked"}
    node["paint"] = {"observation_status": "not_observed", "reason": ""}
    node["typography"] = {"observation_status": "mystery"}
    node["media"] = {"kind": "observation_gap", "observation_status": "observed", "value": "x"}
    node["effects"] = {"observation_status": "observed"}
    violations = doc_emit._check_visual_formation_categories({"visual_formation_tree": node}, "matrix")
    assert any("無言欠落" in item and "geometry" in item for item in violations)
    assert any("kind が observation_gap" in item for item in violations)
    assert any("reason が無い" in item for item in violations)
    assert any("observed|not_observed|blocked" in item for item in violations)
    assert any("kind=observation_gap" in item for item in violations)
    assert any("observed 値" in item for item in violations)
