"""run-intake-revise の P6 (公開成功後の昇格) を行う record-promotion.py の振る舞い。

昇格は Notion を更新した後に走る。以前の手順は python3 -c を段ごとに並べたもので、作り直しの途中で
落ちると正本の一部だけが新しくなり、やり直しの退避 (backup-<rev>/) がその作りかけの正本で上書きされた。
ここでは、正本はすべて通ったときだけ置き換わること、途中で落ちたら元に戻ること、戻し切れなかった後も
同じコマンドのやり直しで収束し、最初の退避が残ることを確かめる。
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import pytest
from conftest import PLUGIN_ROOT, run_script
from test_build_intake_json import _claim_applied, _revise_purpose
from test_build_publication_revision import _build, _canonical, _edit, _revise_true_problem_and_open_issues
from test_validate_promotion import _candidate, _link_canonical_outside

PROMOTE = PLUGIN_ROOT / "skills" / "run-intake-revise" / "scripts" / "record-promotion.py"
DECIDE = PLUGIN_ROOT / "skills" / "run-intake-next-action" / "scripts" / "decide-mode.py"
CONTEXT_FILES = ("context.json", "intake-final.md", "intake.md", "intake.json")
PUBLICATION_FILES = ("intake-final.md", "intake.md", "intake.json")
PAGE_ID = "0123456789abcdef0123456789abcdef"
URL = f"https://www.notion.so/{PAGE_ID}"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _snapshot(out: Path, names=CONTEXT_FILES) -> dict[str, bytes]:
    return {name: (out / name).read_bytes() for name in names}


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _publish(out: Path, candidate: Path, markdown: Path, rev: int = 1) -> str:
    """公開処理が 0 で終わったときの証跡を、公開処理と同じ形で置く (Notion には触れない)。承認値を返す。"""
    data = candidate.read_bytes()
    approved = _sha(data)
    (out / f"intake-published-{approved}.json").write_bytes(data)
    (out / f"revision-request-{rev}.json").write_text(json.dumps({
        "target_section": "3", "user_request": "目的の言い方を直す", "reason": "利用者の追加要望",
        "approved_sha256": approved, "approved_markdown_sha256": _sha(markdown.read_bytes()),
    }, ensure_ascii=False), encoding="utf-8")
    (out / "notion-publish-result.json").write_text(json.dumps({
        "page_id": PAGE_ID, "url": URL, "database_id": "", "mode": "update",
        "published_input_sha256": approved, "published_at": "2026-12-16T10:00:00+0900",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "notion-log.json").write_text(json.dumps({
        "status": "published", "exit_code": 0, "stage": "publish", "page_id": PAGE_ID, "url": URL,
        "mode": "update", "publish_event_id": "e1", "published_input_sha256": approved,
        "intake_sha256": approved, "logged_at": "2026-12-16T10:00:00+0900",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return approved


def _published_context(finalize_output, mutate=_revise_purpose) -> tuple[Path, str, Path]:
    out = finalize_output()
    candidate, markdown = _candidate(out, mutate=mutate)
    return out, _publish(out, candidate, markdown), markdown


def _promote(out: Path, rev: int = 1):
    return run_script(PROMOTE, out, "--rev", str(rev))


def _gate(out: Path):
    return _load(DECIDE, "decide_mode_for_promotion").check_publish_precondition(out / "next-action.json")


def _leftovers(out: Path) -> list[str]:
    return sorted(p.name for p in out.iterdir() if p.name.endswith(".promote") or ".partial-" in p.name)


def test_context_promotion_rebuilds_the_canonical_and_rebinds_the_log(finalize_output) -> None:
    out, approved, markdown = _published_context(finalize_output)
    before = _snapshot(out)
    log_before = json.loads((out / "notion-log.json").read_text(encoding="utf-8"))
    result_before = (out / "notion-publish-result.json").read_bytes()
    # 公開の後、昇格の前は、Notion だけが新しい。後続の照合はまだ公開済みとみなさない。
    assert _gate(out)[0] is False

    proc = _promote(out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "route: context" in proc.stdout
    assert (out / "context.json").read_bytes() == (out / f"intake-published-{approved}.json").read_bytes()
    assert _sha((out / "intake-final.md").read_bytes()) == _sha(markdown.read_bytes())
    assert (out / "intake.md").read_bytes() == (out / "intake-final.md").read_bytes()
    intake = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    assert intake["validation"]["failures"] == []
    log = json.loads((out / "notion-log.json").read_text(encoding="utf-8"))
    assert log["intake_sha256"] == _sha((out / "intake.json").read_bytes())
    assert {k: v for k, v in log.items() if k != "intake_sha256"} == {
        k: v for k, v in log_before.items() if k != "intake_sha256"}
    assert (out / "notion-publish-result.json").read_bytes() == result_before
    assert _snapshot(out / "backup-1") == before
    assert _leftovers(out) == []
    assert _gate(out)[0] is True


@pytest.mark.parametrize("break_it", ["builder", "markdown"])
def test_candidate_that_cannot_be_rebuilt_leaves_the_canonical_untouched(finalize_output, break_it) -> None:
    """P4 の後に入力が変わったなどで作り直しが通らないときは、正本にも退避にも触れずに止まる。"""
    mutate = (lambda c: (_revise_purpose(c), _claim_applied(c))) if break_it == "builder" else _revise_purpose
    out, _, _ = _published_context(finalize_output, mutate=mutate)
    if break_it == "markdown":
        request = json.loads((out / "revision-request-1.json").read_text(encoding="utf-8"))
        request["approved_markdown_sha256"] = "0" * 64
        (out / "revision-request-1.json").write_text(json.dumps(request), encoding="utf-8")
    before, log_before = _snapshot(out), (out / "notion-log.json").read_bytes()

    proc = _promote(out)
    assert proc.returncode == 1
    assert ("FAIL [build]" if break_it == "builder" else "FAIL [sha256]") in proc.stdout
    assert "正本はこの実行の前のまま" in proc.stderr
    assert _snapshot(out) == before
    assert (out / "notion-log.json").read_bytes() == log_before
    assert not (out / "backup-1").exists()
    assert _leftovers(out) == []


def test_failed_rebuild_does_not_write_through_a_linked_canonical(finalize_output) -> None:
    """正本の context.json が出力先の外へのリンクでも、作り直しが落ちた昇格 (exit 1) はリンク先に触れない。"""
    out, _, _ = _published_context(finalize_output, mutate=lambda c: (_revise_purpose(c), _claim_applied(c)))
    targets = _link_canonical_outside(out)

    proc = _promote(out)
    assert proc.returncode == 1
    assert "正本はこの実行の前のまま" in proc.stderr
    assert {path: path.read_bytes() for path in targets} == targets
    assert not (out / "backup-1").exists()


def _drop_approval(out: Path, approved: str) -> None:
    request = json.loads((out / "revision-request-1.json").read_text(encoding="utf-8"))
    del request["approved_sha256"]
    (out / "revision-request-1.json").write_text(json.dumps(request), encoding="utf-8")


def _tamper_published(out: Path, approved: str) -> None:
    path = out / f"intake-published-{approved}.json"
    path.write_bytes(path.read_bytes() + b"\n")


def _other_publish_in(name: str):
    def change(out: Path, approved: str) -> None:
        payload = json.loads((out / name).read_text(encoding="utf-8"))
        payload["published_input_sha256"] = "f" * 64
        (out / name).write_text(json.dumps(payload), encoding="utf-8")
    return change


def _evidence_before_the_digest(out: Path, approved: str) -> None:
    """published_input_sha256 を記録する前の版の公開処理が書いた、値の無い証跡。"""
    for name in ("notion-log.json", "notion-publish-result.json"):
        payload = json.loads((out / name).read_text(encoding="utf-8"))
        payload.pop("published_input_sha256")
        (out / name).write_text(json.dumps(payload), encoding="utf-8")


def _already_recorded(out: Path, approved: str) -> None:
    (out / "revision-log.jsonl").write_text(json.dumps({
        "revision_no": 1, "timestamp": "2026-12-16T10:00:00+09:00", "target_section": "3",
        "user_request": "r", "applied_changes": ["c"], "notion_page_url": URL}, ensure_ascii=False) + "\n",
        encoding="utf-8")


@pytest.mark.parametrize("change, message, republish", [
    (_drop_approval, "approved_sha256 が無い", False),
    (_tamper_published, "公開した後に書き換わった", False),
    (_other_publish_in("notion-log.json"), "別の公開で上書きされた", True),
    (_other_publish_in("notion-publish-result.json"), "別の公開で上書きされた", True),
    (_evidence_before_the_digest, "記録する前の版の公開処理が書いた証跡", True),
    (_already_recorded, "revision_no=1 の行がある", False),
], ids=["no-approval", "published-copy-changed", "log-of-another-publish", "result-of-another-publish",
        "evidence-before-the-digest", "already-recorded"])
def test_evidence_that_is_not_the_approved_publish_is_refused(finalize_output, change, message, republish) -> None:
    """republish: 証跡は公開処理だけが書くので、このコマンドのやり直しではなく同じ候補の公開し直しへ案内する。"""
    out, approved, _ = _published_context(finalize_output)
    change(out, approved)
    before = _snapshot(out)

    proc = _promote(out)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert message in proc.stderr
    assert ("receipt flow をもう一度通して公開してから昇格する" in proc.stderr) is republish
    assert _snapshot(out) == before
    assert not (out / "backup-1").exists()


def test_existing_backup_is_kept_and_a_second_run_converges(finalize_output) -> None:
    out, _, _ = _published_context(finalize_output)
    backup = out / "backup-1"
    backup.mkdir()
    (backup / "context.json").write_text("前回の試行で退避した昇格前の正本", encoding="utf-8")

    first = _promote(out)
    assert first.returncode == 0, first.stdout + first.stderr
    assert "KEEP [backup] backup-1/" in first.stdout
    promoted = _snapshot(out, (*CONTEXT_FILES, "notion-log.json"))
    second = _promote(out)
    assert second.returncode == 0, second.stdout + second.stderr
    assert _snapshot(out, (*CONTEXT_FILES, "notion-log.json")) == promoted
    assert sorted(p.name for p in backup.iterdir()) == ["context.json"]
    assert (backup / "context.json").read_text(encoding="utf-8") == "前回の試行で退避した昇格前の正本"


def _failing_replace(monkeypatch, fail_from: int, fail_until: int | None = None) -> None:
    """os.replace の fail_from 回目から (fail_until 回目まで) を空き容量の不足として落とす。"""
    real, calls = os.replace, []

    def flaky(src, dst):
        calls.append(Path(dst).name)
        if len(calls) >= fail_from and (fail_until is None or len(calls) <= fail_until):
            raise OSError(28, "No space left on device")
        return real(src, dst)

    monkeypatch.setattr(os, "replace", flaky)


def test_failure_while_replacing_restores_what_was_replaced(finalize_output, monkeypatch, capsys) -> None:
    out, _, _ = _published_context(finalize_output)
    before = _snapshot(out, (*CONTEXT_FILES, "notion-log.json"))
    promote = _load(PROMOTE, "record_promotion_restore")
    _failing_replace(monkeypatch, fail_from=3, fail_until=3)

    assert promote.main([str(out), "--rev", "1"]) == 1
    assert "元に戻した" in capsys.readouterr().err
    assert _snapshot(out, (*CONTEXT_FILES, "notion-log.json")) == before
    assert _snapshot(out / "backup-1") == _snapshot(out)
    assert _leftovers(out) == []


def _failing_cleanup(monkeypatch) -> None:
    """一時ファイル (.promote) を消す unlink だけを、権限の不足として落とす。"""
    real = Path.unlink

    def stuck(self, *args, **kwargs):
        if self.name.endswith(".promote"):
            raise PermissionError(13, "Permission denied", str(self))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", stuck)


@pytest.mark.parametrize("fail_until, code, message", [(3, 1, "元に戻した"), (None, 3, "戻せなかった")])
def test_cleanup_that_cannot_remove_staged_files_still_restores_and_reports(
        finalize_output, monkeypatch, capsys, fail_until, code, message) -> None:
    """一時ファイルを消せなくても、置き換えた正本の復元へ進み、exit 1 (前のまま) か 3 (戻せない) で終わる。

    後片付けの失敗が復元より先に外へ出ると、半分置き換わった正本のまま未処理の例外で終わってしまう。"""
    out, _, _ = _published_context(finalize_output)
    before = _snapshot(out, (*CONTEXT_FILES, "notion-log.json"))
    promote = _load(PROMOTE, f"record_promotion_cleanup_{code}")
    _failing_replace(monkeypatch, fail_from=3, fail_until=fail_until)
    _failing_cleanup(monkeypatch)

    assert promote.main([str(out), "--rev", "1"]) == code
    assert message in capsys.readouterr().err
    if code == 1:
        assert _snapshot(out, (*CONTEXT_FILES, "notion-log.json")) == before
    else:
        assert _gate(out)[0] is False


def test_rerun_after_an_unrestorable_failure_converges_and_keeps_the_first_backup(
        finalize_output, monkeypatch, capsys) -> None:
    out, _, markdown = _published_context(finalize_output)
    before = _snapshot(out)
    promote = _load(PROMOTE, "record_promotion_rerun")
    _failing_replace(monkeypatch, fail_from=3)

    assert promote.main([str(out), "--rev", "1"]) == 3
    assert "戻せなかった" in capsys.readouterr().err
    # 置き換えが半分で止まった正本は、notion-log.json を結び直していないので公開済みとみなさない。
    assert _snapshot(out) != before
    assert _gate(out)[0] is False
    assert _leftovers(out) == []

    monkeypatch.undo()
    proc = _promote(out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "KEEP [backup] backup-1/" in proc.stdout
    assert _snapshot(out / "backup-1") == before
    assert _sha((out / "intake-final.md").read_bytes()) == _sha(markdown.read_bytes())
    assert _gate(out)[0] is True


def test_publication_copy_promotion_takes_the_published_bytes_without_the_gates(tmp_path: Path) -> None:
    out = _canonical(tmp_path)
    markdown = _edit(out, _revise_true_problem_and_open_issues)
    assert _build(out, markdown).returncode == 0
    approved = _publish(out, out / "intake-revision-1.json", markdown)
    before = _snapshot(out, PUBLICATION_FILES)

    proc = _promote(out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "route: publication" in proc.stdout
    assert "[gates]" not in proc.stdout
    assert (out / "intake.json").read_bytes() == (out / "intake-revision-1.json").read_bytes()
    assert (out / "intake-final.md").read_bytes() == markdown.read_bytes() == (out / "intake.md").read_bytes()
    assert not (out / "context.json").exists()
    assert sorted(p.name for p in (out / "backup-1").iterdir()) == sorted(PUBLICATION_FILES)
    assert _snapshot(out / "backup-1", PUBLICATION_FILES) == before
    assert json.loads((out / "notion-log.json").read_text(encoding="utf-8"))["intake_sha256"] == approved


def test_publication_copy_markdown_changed_after_gate_r_is_refused(tmp_path: Path) -> None:
    out = _canonical(tmp_path)
    markdown = _edit(out, _revise_true_problem_and_open_issues)
    assert _build(out, markdown).returncode == 0
    _publish(out, out / "intake-revision-1.json", markdown)
    markdown.write_text(markdown.read_text(encoding="utf-8") + "\n公開した後で足した一行\n", encoding="utf-8")
    before = _snapshot(out, PUBLICATION_FILES)

    proc = _promote(out)
    assert proc.returncode == 1
    assert "Gate R の後に書き換わった" in proc.stderr
    assert _snapshot(out, PUBLICATION_FILES) == before


def test_output_dir_without_a_route_is_a_usage_error(finalize_output) -> None:
    out, _, _ = _published_context(finalize_output)
    (out / "context.json").unlink()
    intake = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    intake.pop("publication", None)
    (out / "intake.json").write_text(json.dumps(copy.deepcopy(intake)), encoding="utf-8")

    proc = _promote(out)
    assert proc.returncode == 2
    assert "経路が決まらない" in proc.stderr
