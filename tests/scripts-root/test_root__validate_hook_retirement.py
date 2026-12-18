"""旧フックの退役ルールと、残したファイルの起動互換性。"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OLD = "plugins/example/hooks/guard.py"
DEST = "scripts/guard.py"
CONFIG = "plugins/example/hooks/hooks.json"
RETIRED = datetime(2026, 12, 16, 0, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def check_module():
    return load_script(ROOT / "scripts/validate-hook-retirement.py")


def load_script(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_runtime_projections_match_the_canonical_parser(check_module):
    count, errors = check_module.sync_projections(ROOT, check_only=True)
    assert count > 0
    assert errors == []
    graphs = [
        path for path in check_module.projection_paths(ROOT)
        if path.name == "extract-capability-dependency-graph.py"
    ]
    assert len({path.read_bytes() for path in graphs}) == 1


def test_new_manual_copy_is_detected(check_module, tmp_path, monkeypatch):
    copy = tmp_path / "plugins/example/scripts/check-extra.py"
    copy.parent.mkdir(parents=True)
    copy.write_text("def has_retired_hook_marker(path):\n    return True\n", encoding="utf-8")
    monkeypatch.setattr(
        check_module, "git", lambda *args, **kwargs: f"{copy.relative_to(tmp_path).as_posix()}\0",
    )
    assert check_module.projection_paths(tmp_path) == [copy]
    _, errors = check_module.sync_projections(tmp_path, check_only=True)
    assert any("投影範囲を一つ指定" in error and "check-extra.py" in error for error in errors)


def test_sync_projections_repairs_only_the_parser_block(check_module, tmp_path, monkeypatch):
    copy = tmp_path / "check-extra.py"
    canonical = (ROOT / "scripts/validate-hook-retirement.py").read_bytes()
    _, block, _ = check_module.projection_parts(canonical)
    before = b"import re\n"
    after = b"outside = 42\n"
    copy.write_bytes(before + block.replace(b"source.removeprefix(shebang)", b"source") + after)
    monkeypatch.setattr(check_module, "projection_paths", lambda root: [copy])

    count, errors = check_module.sync_projections(tmp_path, check_only=True)
    assert count == 1 and "正本と一致しません" in errors[0]
    assert check_module.sync_projections(tmp_path, check_only=False) == (1, [])
    assert copy.read_bytes() == before + block + after


@pytest.fixture(scope="module")
def classifiers(check_module):
    paths = check_module.projection_paths(ROOT)
    paths.append(ROOT / "scripts/validate-plugin-completeness.py")
    naming = load_script(ROOT / "scripts/lint-script-naming.py")
    return [
        ("正本", check_module.is_retired_hook),
        ("命名検査", naming.retirement_classifier()),
        *((str(path.relative_to(ROOT)), load_script(path).is_retired_hook) for path in paths),
    ]


PY_MARKER = "# retired-hook: since=2026-12-16 replaced_by=none\n"
PY_BODY = 'import sys\n\nif __name__ == "__main__":\n    sys.stdin.buffer.read()\n'
PY_SHEBANG = "#!/usr/bin/env python3\n"
SH_SHEBANG = "#!/bin/sh\n"
SH_BODY = "cat >/dev/null\nexit 0\n"
PY_DRAIN = PY_MARKER + PY_BODY
SH_DRAIN = SH_SHEBANG + PY_MARKER + SH_BODY


@pytest.mark.parametrize("local, source, retired", [
    ("hooks/old.py", PY_DRAIN, True),
    ("hooks/old.py", PY_SHEBANG + PY_DRAIN, True),
    ("hooks/old.sh", SH_DRAIN, True),
    ("hooks/old.sh", PY_MARKER + SH_BODY, False),
    ("hooks/old.sh", SH_DRAIN.replace(SH_SHEBANG, "#!/bin/bash\n"), False),
    ("hooks/old.py", SH_SHEBANG + PY_DRAIN, False),
    ("hooks/old.sh", PY_SHEBANG + PY_MARKER + SH_BODY, False),
    ("hooks/old.js", PY_DRAIN, False),
    ("hooks/old.py", PY_SHEBANG + "# コメント\n" + PY_DRAIN, False),
    ("hooks/old.py", PY_DRAIN.removesuffix("\n"), False),
    ("hooks/old.py", PY_MARKER + "import sys\n\nsys.stdin.buffer.read()\n", False),
    ("hooks/old.py", PY_MARKER.removesuffix("\n"), False),
    ("hooks/old.sh", SH_DRAIN.replace("\n", "\r\n"), False),
    ("hooks/old.py", "\ufeff" + PY_DRAIN, False),
    ("hooks/old.py", "\ufeff" + PY_SHEBANG + PY_DRAIN, False),
    ("hooks/old.py", PY_DRAIN.replace("2026-12-16", "2026-02-29"), False),
    ("hooks/old.py", PY_DRAIN.replace("2026-12-16", "2026-12-17"), False),
    ("hooks/old.py", PY_MARKER + "print('active')\n", False),
    ("hooks/old.py", PY_MARKER.replace("=none", "=hooks/old.py") + PY_BODY, False),
])
def test_retirement_boundary_cases(tmp_path, check_module, classifiers, local, source, retired):
    hook = tmp_path / local
    hook.parent.mkdir()
    hook.write_bytes(source.encode("utf-8"))
    repo_relative = f"plugins/example/{local}"
    if retired:
        check_module.parse_tombstone(repo_relative, source, RETIRED.date())
    else:
        with pytest.raises(ValueError):
            check_module.parse_tombstone(repo_relative, source, RETIRED.date())

    for label, classify in classifiers:
        assert classify(hook, tmp_path, today=RETIRED.date()) is retired, label


@pytest.mark.parametrize("error", [PermissionError, FileNotFoundError])
def test_unreadable_hook_stays_active(tmp_path, monkeypatch, classifiers, error):
    hook = tmp_path / "old.py"
    hook.write_text(PY_DRAIN, encoding="utf-8")
    read_bytes = Path.read_bytes

    def read(path):
        if path == hook:
            raise error(os.fspath(path))
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", read)
    for label, classify in classifiers:
        assert classify(hook, tmp_path, today=RETIRED.date()) is False, label


def test_non_utf8_hook_stays_active(tmp_path, classifiers):
    hook = tmp_path / "old.py"
    hook.write_bytes(PY_DRAIN.encode("utf-8") + b"\xff")
    for label, classify in classifiers:
        assert classify(hook, tmp_path, today=RETIRED.date()) is False, label


@pytest.mark.parametrize("offset, day, hour, minute, accepted", [
    pytest.param(11, 16, 0, 30, True, id="AEDT"),
    pytest.param(13, 16, 2, 0, True, id="NZDT"),
    pytest.param(14, 16, 2, 0, True, id="UTC+14"),
    pytest.param(-12, 16, 23, 30, True, id="UTC-12"),
    pytest.param(14, 15, 23, 59, False, id="UTC+14-before-midnight"),
    pytest.param(14, 16, 0, 0, True, id="UTC+14-at-midnight"),
])
def test_since_date_accepts_today_in_every_region(check_module, classifiers, tmp_path, monkeypatch,
                                                 offset, day, hour, minute, accepted):
    now = datetime(2026, 12, day, hour, minute, tzinfo=timezone(timedelta(hours=offset)))

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    hook = tmp_path / "hooks/guard.py"
    hook.parent.mkdir()
    hook.write_text(PY_DRAIN, encoding="utf-8")
    base = PluginFiles({CONFIG: config("hooks/guard.py"), OLD: "print('active')\n"})
    head = PluginFiles({CONFIG: "{}", OLD: PY_DRAIN})
    assert (check_module.check(base, head, now) == []) is accepted
    for label, classify in classifiers:
        monkeypatch.setitem(classify.__globals__, "datetime", FixedClock)
        assert classify(hook, tmp_path) is accepted, label


@pytest.mark.parametrize("local, source", [
    ("hooks/old.py", PY_DRAIN),
    ("hooks/old.py", PY_SHEBANG + PY_DRAIN),
    ("hooks/old.sh", SH_DRAIN),
])
def test_bom_diagnostic_names_the_hook_and_the_fix(check_module, local, source):
    path = f"plugins/example/{local}"
    base = PluginFiles({CONFIG: config(local), path: "active"})
    head = PluginFiles({CONFIG: "{}", path: "\ufeff" + source})
    assert check_module.check(base, head, RETIRED) == [f"{path}: 退役ファイルの先頭の UTF-8 BOM を外してください"]


@pytest.mark.parametrize("side", ["base", "worktree"])
def test_non_utf8_retirement_is_reported_per_path(tmp_path, monkeypatch, side):
    config_path = tmp_path / CONFIG
    config_path.parent.mkdir(parents=True)
    config_path.write_text("{}", encoding="utf-8")
    hook_dir = config_path.parent
    header = b"#!/bin/sh\n# retired-hook: since=2020-01-01 replaced_by=none\n"
    invalid = hook_dir / "bad-encoding.sh"
    invalid.write_bytes(header + b"\0\xff")
    # 印のないバイナリは退役対象外。別ファイルの雛形違反も同じ実行で出す。
    (hook_dir / "active.py").write_bytes(b"# active\n# retired-hook\xff")
    (hook_dir / "wrong-body.sh").write_bytes(header + b"exit 2\n")
    (hook_dir / "ok.sh").write_bytes(header + SH_BODY.encode("ascii"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")

    def run_git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    run_git("init", "-q", "--template=")
    run_git("add", "plugins")
    run_git("-c", "user.name=fixture", "-c", "user.email=fixture@example.com",
            "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
    if side == "worktree":
        invalid.write_bytes(header + SH_BODY.encode("ascii"))
        run_git("add", invalid.relative_to(tmp_path).as_posix())
        run_git("-c", "user.name=fixture", "-c", "user.email=fixture@example.com",
                "-c", "commit.gpgsign=false", "commit", "-qm", "valid UTF-8")
        invalid.write_bytes(header + b"\0\xff")
    else:
        invalid.write_bytes(header + SH_BODY.encode("ascii"))

    result = subprocess.run(
        [sys.executable, "-I", str(ROOT / "scripts/validate-hook-retirement.py"), "--base", "HEAD", "--worktree"],
        cwd=tmp_path, capture_output=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 1, result.stderr
    assert "plugins/example/hooks/bad-encoding.sh: 退役ファイルを UTF-8" in result.stderr
    assert "plugins/example/hooks/wrong-body.sh: 退役ファイルの処理" in result.stderr
    assert "active.py:" not in result.stderr
    assert "ok.sh:" not in result.stderr


@pytest.mark.parametrize("locale", ["C", "C.UTF-8"])
def test_git_finds_marker_candidates_in_worktree_and_ref(check_module, tmp_path, monkeypatch, locale):
    candidates = {
        "plain.py": PY_DRAIN,
        "bom.py": "\ufeff" + PY_DRAIN,
        "shebang.py": PY_SHEBANG + PY_DRAIN,
        "bom-and-shebang.py": "\ufeff" + PY_SHEBANG + PY_DRAIN,
        "wrong.sh": "#!/bin/bash\n" + PY_MARKER + SH_BODY,
        "tab.py": PY_DRAIN.replace("# retired-hook", "#\tretired-hook"),
    }
    hook_dir = tmp_path / "plugins/example/hooks"
    hook_dir.mkdir(parents=True)
    monkeypatch.setenv("LC_ALL", locale)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name, source in candidates.items():
        (hook_dir / name).write_bytes(source.encode("utf-8"))
    (hook_dir / "body.py").write_bytes((PY_SHEBANG + "# 本文\n" + PY_DRAIN).encode("utf-8"))

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q", "--template=")
    git("add", "plugins")
    git("-c", "user.name=fixture", "-c", "user.email=fixture@example.com",
        "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
    untracked = hook_dir / "untracked.py"
    untracked.write_bytes(PY_DRAIN.encode("utf-8"))
    assert check_module.PluginFiles(None, tmp_path).marked_paths() == {
        f"plugins/example/hooks/{name}" for name in (*candidates, untracked.name)
    }
    assert check_module.PluginFiles("HEAD", tmp_path).marked_paths() == {
        f"plugins/example/hooks/{name}" for name in candidates
    }


@pytest.mark.parametrize("replacement", ["none", DEST])
def test_generated_python_tombstone_import_is_inert(check_module, tmp_path, monkeypatch, replacement):
    if replacement == "none":
        body = check_module.PYTHON_DRAIN
    else:
        body = check_module.PYTHON_FORWARD.format(relative=json.dumps("../" + replacement))
    hook = tmp_path / "guard.py"
    hook.write_text(PY_SHEBANG + PY_MARKER.replace("=none", f"={replacement}") + body, encoding="utf-8")

    def unexpected(*args, **kwargs):
        pytest.fail("退役ファイルの import 中に標準入力またはプロセスを操作しました")

    class ProtectedInput:
        @property
        def buffer(self):
            return unexpected()

    monkeypatch.setattr(sys, "stdin", ProtectedInput())
    monkeypatch.setattr(os, "execv", unexpected)
    monkeypatch.setattr(subprocess, "run", unexpected)
    monkeypatch.setattr(sys, "exit", unexpected)
    load_script(hook)


class PluginFiles:
    def __init__(self, files, retired_at=RETIRED):
        self.files = files
        self.modes = dict.fromkeys(files, "100644")
        self.ref = "fixture"
        self.retired_at = retired_at

    def read(self, path):
        return self.files[path]

    def exists(self, path):
        return path in self.files

    def marked_paths(self):
        return {path for path, text in self.files.items() if "# retired-hook:" in text}

    def retirement_started(self, path, today):
        return self.retired_at


def config(relative):
    command = f'python3 "${{PLUGIN_ROOT:-${{CLAUDE_PLUGIN_ROOT}}}}/{relative}" pretool'
    return json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"command": command}]}]}})


def test_retiring_hook_requires_a_tombstone_even_if_old_body_still_exists(check_module):
    base = PluginFiles({CONFIG: config("hooks/guard.py"), OLD: "print('before')\n"})
    for head in (PluginFiles({CONFIG: "{}"}), PluginFiles({CONFIG: "{}", OLD: base.read(OLD)})):
        assert check_module.check(base, head, RETIRED)[0].startswith(OLD)

    new_path = "plugins/example/" + DEST
    source = (ROOT / "plugins/skill-governance-adapters/hooks/build-external-mutation-guard.py").read_text()
    fixed = PluginFiles({CONFIG: config(DEST), new_path: "print('after')\n",
                         OLD: source.replace("build-external-mutation-guard.py", "guard.py")})
    assert check_module.check(base, fixed, RETIRED) == []
    assert check_module.check(base, PluginFiles({CONFIG: "{}", OLD: fixed.read(OLD)}), RETIRED)
    for altered in (fixed.read(OLD).replace('"-I", ', ""), fixed.read(OLD).replace("since=", "date=")):
        bad = PluginFiles({**fixed.files, OLD: altered})
        assert any(OLD in error for error in check_module.check(base, bad, RETIRED))


@pytest.mark.parametrize("offset_seconds, allowed", [(-1, False), (0, True), (1, True)])
def test_backdated_marker_does_not_shorten_retention(check_module, offset_seconds, allowed):
    source = (ROOT / "plugins/skill-intake/hooks/hook-guard-skillgen.py").read_text()
    live = PluginFiles({CONFIG: config("hooks/guard.py"), OLD: "print('before')\n"})
    base = PluginFiles({CONFIG: "{}", OLD: source.replace("2026-12-16", "2026-11-01")})
    assert check_module.check(live, base, RETIRED) == []
    removed = PluginFiles({CONFIG: "{}"})
    assert check_module.check(base, removed, RETIRED)
    now = RETIRED + timedelta(days=check_module.RETENTION_DAYS, seconds=offset_seconds)
    assert (not check_module.check(base, removed, now)) == allowed


def test_history_uses_first_parent_and_current_retirement(check_module, monkeypatch):
    source = (ROOT / "plugins/skill-intake/hooks/hook-guard-skillgen.py").read_text()
    started = str(int(RETIRED.timestamp()))
    actual = {
        ("rev-parse", "--verify", "--end-of-options", "base^{commit}"): "base\n",
        ("ls-tree", "-rz", "base", "--", "plugins/"): "",
        ("rev-parse", "--is-shallow-repository"): "false\n",
        ("log", "--first-parent", "--no-renames", "--no-show-signature", "--format=%H %ct", "base", "--", OLD):
            f"edit 1798000000\nmerge {started}\nactive 1796000000\nprior-retirement 1795000000\n",
    }
    for commit, content in (("edit", source), ("merge", source), ("active", "print('active')\n")):
        actual[("ls-tree", "-z", commit, "--", OLD)] = f"100644 blob oid\t{OLD}\0"
        actual[("show", f"{commit}:{OLD}")] = content.encode("utf-8")

    def git(*args, root=None):
        assert root == ROOT
        return actual[args]

    monkeypatch.setattr(check_module, "git", git)
    monkeypatch.setattr(check_module, "git_bytes", git)
    base = check_module.PluginFiles("base", ROOT)
    assert base.retirement_started(OLD, RETIRED.date()) == RETIRED
    actual[("rev-parse", "--is-shallow-repository")] = "true\n"
    with pytest.raises(ValueError, match="完全な Git 履歴"):
        base.retirement_started(OLD, RETIRED.date())


@pytest.mark.parametrize("plugin, script", [
    ("skill-intake", "hook-guard-skillgen.py"),
    ("plugin-dev-planner", "hook-validate-plugin-plan.py"),
    ("guide-doc-generator", "guard-handout-external-ref.py"),
])
def test_retired_hooks_accept_old_payloads(plugin, script):
    hook = ROOT / "plugins" / plugin / "hooks" / script
    result = subprocess.run([sys.executable, "-I", str(hook)], input=b'{"session_id":"previous"}',
                            capture_output=True, check=False)
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")


@pytest.mark.parametrize("simulate_windows", [False, True])
@pytest.mark.parametrize("plugin, relative, replacement", [
    ("skill-governance-adapters", "hooks/build-external-mutation-guard.py",
     "scripts/build-external-mutation-guard.py"),
    ("harness-creator", "scripts/antigravity-hooks.py", "scripts/manage-antigravity-hooks.py"),
])
def test_forwarder_preserves_argv_stdin_stdout_and_exit(tmp_path, simulate_windows, plugin, relative, replacement):
    source = ROOT / "plugins" / plugin / relative
    hook = tmp_path / relative
    hook.parent.mkdir()
    hook.write_bytes(source.read_bytes())
    delegate = tmp_path / replacement
    delegate.parent.mkdir(exist_ok=True)
    delegate.write_text(
        "import json, sys\n"
        "print(json.dumps([sys.flags.isolated, sys.argv[1:], sys.stdin.buffer.read().hex()]))\n"
        "print('delegate', file=sys.stderr)\n"
        "raise SystemExit(2)\n",
        encoding="utf-8",
    )
    payload = b'{"session_id":"previous"}\n\xff'
    args = ["pretool", "space in arg"]
    launcher = [sys.executable, "-I"]
    if simulate_windows and sys.platform != "win32":
        launcher += [
            "-c",
            "import runpy, subprocess, sys\n"
            "sys.argv.pop(0)\n"
            "sys.platform = 'win32'\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')\n",
        ]
    result = subprocess.run([*launcher, str(hook), *args], input=payload, cwd=tmp_path,
                            capture_output=True, check=False)
    assert result.returncode == 2
    assert json.loads(result.stdout) == [1, args, payload.hex()]
    assert result.stderr == b"delegate\n"


@pytest.mark.parametrize("suffix", ["", "; exit $?"])
def test_removed_shell_hook_is_detected(check_module, suffix):
    old_shell = "plugins/example/hooks/notify.sh"
    command = '"${CLAUDE_PLUGIN_ROOT}/hooks/notify.sh"' + suffix
    manifest = json.dumps({"hooks": {"Stop": [{"hooks": [{"command": command}]}]}})
    base = PluginFiles({CONFIG: manifest, old_shell: "#!/bin/sh\n"})
    assert check_module.check(base, PluginFiles({CONFIG: "{}"}), RETIRED)[0].startswith(old_shell)
    source = "#!/bin/sh\n# retired-hook: since=2026-12-16 replaced_by=none\ncat >/dev/null\nexit 0\n"
    assert check_module.check(base, PluginFiles({CONFIG: "{}", old_shell: source}), RETIRED) == []


@pytest.mark.parametrize("command", [
    'python3 "${CLAUDE_PLUGIN_ROOT:-.}/hooks/x.py"',
    "sh -c 'python3 $CLAUDE_PLUGIN_ROOT/hooks/x.py'",
    "node ${CLAUDE_PLUGIN_ROOT}/hooks/x.mjs",
    "python3 /somewhere/hooks/x.py",
    "python3 ../hooks/x.py",
    r'python3 "C:\somewhere\hooks\x.py"',
    "python3 hooks/x.py; node ./hooks/run.cjs",
])
def test_unresolved_script_token_fails_the_entire_command(check_module, command):
    tree = PluginFiles({CONFIG: json.dumps({"command": command})})
    with pytest.raises(ValueError, match="解釈できません") as raised:
        check_module.hook_references(tree)
    assert CONFIG in str(raised.value) and command in str(raised.value)


def test_antigravity_bridge_tracks_launcher_and_plugin_hook(check_module):
    config_path = f"plugins/example/{check_module.ANTIGRAVITY_CONFIG}"
    manifest = json.dumps({"command": "python3 -B ./scripts/antigravity-hook-bridge.py PreToolUse hooks/guard.py"})
    bridge = "plugins/harness-creator/scripts/antigravity-hook-bridge.py"
    base = PluginFiles({config_path: manifest, bridge: "# bridge\n", OLD: "# guard\n"})
    assert check_module.hook_references(base) == {bridge, OLD}
    assert check_module.check(base, PluginFiles({config_path: "{}"}), RETIRED) == [
        f"{path}: 旧パスの退役ファイルを 30 日間残してください" for path in (OLD, bridge)
    ]


@pytest.mark.parametrize("empty_side", ["base", "head"])
def test_cli_errors_when_hook_configs_are_missing(check_module, monkeypatch, capsys, empty_side):
    monkeypatch.setattr(check_module, "git", lambda *args: str(ROOT))
    monkeypatch.setattr(check_module, "PluginFiles",
                        lambda ref, root: PluginFiles({} if ref == empty_side else {CONFIG: "{}"}))
    monkeypatch.setattr(sys, "argv", ["validate-hook-retirement.py", "--base", "base", "--head", "head"])
    assert check_module.main() == 2
    assert "hook 設定が見つかりません" in capsys.readouterr().err


@pytest.mark.parametrize("invalid, diagnostic", [
    (b'{"x":"\xff"}', "UTF-8 として読み取れません"),
    (b'{\n"hooks": ]}', "2 行"),
])
@pytest.mark.parametrize("side", ["base", "head"])
def test_cli_names_hook_config_with_invalid_utf8_or_json(check_module, monkeypatch, capsys, invalid, diagnostic, side):
    valid_tree = PluginFiles({CONFIG: "{}"})
    invalid_tree = PluginFiles({CONFIG: "{}"})
    invalid_tree.read = lambda path: invalid.decode("utf-8")
    monkeypatch.setattr(check_module, "git", lambda *args: str(ROOT))
    monkeypatch.setattr(check_module, "PluginFiles", lambda ref, root: invalid_tree if ref == side else valid_tree)
    monkeypatch.setattr(sys, "argv", ["validate-hook-retirement.py", "--base", "base", "--head", "head"])
    assert check_module.main() == 2
    error = capsys.readouterr().err
    assert f"{CONFIG}: hook 設定" in error
    assert diagnostic in error


def test_cli_resolves_worktree_files_from_subdirectory(check_module, tmp_path, monkeypatch, capsys):
    config_path = tmp_path / CONFIG
    config_path.parent.mkdir(parents=True)
    config_path.write_text(config("hooks/guard.py"), encoding="utf-8")
    monkeypatch.chdir(config_path.parent)

    def git(*args, root=None, no_match=False):
        if args == ("rev-parse", "--show-toplevel"):
            return str(tmp_path)
        assert root == tmp_path
        return {
            "rev-parse": "base\n",
            "ls-tree": f"100644 blob oid\t{CONFIG}\0",
            "ls-files": f"{CONFIG}\0",
            "show": "{}",
            "grep": "",
        }[args[0]]

    monkeypatch.setattr(check_module, "git", git)
    monkeypatch.setattr(check_module, "git_bytes", lambda *args, **kwargs: git(*args, **kwargs).encode("utf-8"))
    monkeypatch.setattr(sys, "argv", ["validate-hook-retirement.py", "--base", "base", "--worktree"])
    assert check_module.main() == 1
    assert f"{OLD}: 現行 hook" in capsys.readouterr().err
