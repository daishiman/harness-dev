"""lint-script-frontmatter.py の PEP 723 frontmatter 検証を独立に網羅する (scripts4 系列)。

対象 script:
  plugins/skill-governance-lint/scripts/lint-script-frontmatter.py

extract_frontmatter (純パーサ) と main (ディレクトリ走査 + 違反/exemption 分岐) の
全経路をゼロから被覆する。純ローカル meta-lint (network=false, write-scope=none) のため stub 不要。
全 fixture は tmp_path に書き出し repo を一切汚染しない。main は in-process(monkeypatch argv)と
subprocess(__main__ ガード + exit code 契約)双方で確認する。
"""
import hashlib
import importlib.util
import json
import posixpath
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins" / "skill-governance-lint" / "scripts" / "lint-script-frontmatter.py"

# REQUIRED_KEYS 全部を備えた最小合格 frontmatter を素片化したテンプレ
GOOD_FM = (
    "#!/usr/bin/env python3\n"
    "# /// script\n"
    "# name: sample\n"
    "# purpose: do a thing\n"
    "# inputs:\n"
    "#   - argv: x\n"
    "# outputs:\n"
    "#   - stdout: y\n"
    "# contexts: [E]\n"
    "# network: false\n"
    "# write-scope: none\n"
    "# dependencies: []\n"
    "# ///\n"
    '"""body."""\n'
)


def _load():
    spec = importlib.util.spec_from_file_location("lint_script_frontmatter_r4_uut", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def MOD():
    return _load()


def _run(args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
    )


def _write_py(d: Path, name: str, content: str) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text(content, encoding="utf-8")
    return p


# ---------------------------------------------------------------------------
# extract_frontmatter
# ---------------------------------------------------------------------------
def test_extract_full_keys(MOD):
    fm = MOD.extract_frontmatter(GOOD_FM)
    assert fm is not None
    for k in MOD.REQUIRED_KEYS:
        assert k in fm
    # スカラー値は trim される
    assert fm["name"] == "sample"
    assert fm["network"] == "false"


def test_extract_no_block_returns_none(MOD):
    # "# /// script" が無ければ None
    assert MOD.extract_frontmatter("#!/usr/bin/env python3\nprint('hi')\n") is None


def test_extract_unterminated_block_returns_none(MOD):
    # 開始はあるが "# ///" 終端が無い → None
    text = "# /// script\n# name: x\n# purpose: y\n"
    assert MOD.extract_frontmatter(text) is None


def test_extract_list_continuation_appends_to_last_key(MOD):
    # "- item" 行は直前キーへ連結される (last_key 経路)
    text = (
        "# /// script\n"
        "# inputs:\n"
        "#   - a\n"
        "#   - b\n"
        "# ///\n"
    )
    fm = MOD.extract_frontmatter(text)
    assert "inputs" in fm
    assert "- a" in fm["inputs"] and "- b" in fm["inputs"]


def test_extract_blank_comment_line_skipped(MOD):
    # ブロック内の空コメント (body が空) は continue される
    text = (
        "# /// script\n"
        "#\n"
        "# name: z\n"
        "# ///\n"
    )
    fm = MOD.extract_frontmatter(text)
    assert fm == {"name": "z"}


def test_extract_dash_line_without_prior_key_ignored(MOD):
    # last_key が無い状態の "- " 行はどの分岐にも入らず無視される
    text = (
        "# /// script\n"
        "#   - orphan\n"
        "# name: w\n"
        "# ///\n"
    )
    fm = MOD.extract_frontmatter(text)
    assert fm == {"name": "w"}


def test_extract_colon_in_value_partitions_only_first(MOD):
    # partition(":") は最初のコロンのみで分割し、値側のコロンは残す
    text = (
        "# /// script\n"
        "# requires-python: \">=3.9\"\n"
        "# ///\n"
    )
    fm = MOD.extract_frontmatter(text)
    assert fm["requires-python"] == '">=3.9"'


# ---------------------------------------------------------------------------
# main — 正常系
# ---------------------------------------------------------------------------
def _argv(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["lint-script-frontmatter.py", *args])


def test_main_all_good_returns_0(MOD, tmp_path, monkeypatch, capsys):
    _write_py(tmp_path, "good.py", GOOD_FM)
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 0
    err = capsys.readouterr().err
    assert "OK (checked=1" in err


def test_main_exempt_init_skipped(MOD, tmp_path, monkeypatch, capsys):
    # __init__.py は EXEMPT_NAMES で走査対象外 → checked に数えられない
    _write_py(tmp_path, "__init__.py", "x = 1\n")
    _write_py(tmp_path, "good.py", GOOD_FM)
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 0
    assert "checked=1" in capsys.readouterr().err


def test_main_pycache_skipped(MOD, tmp_path, monkeypatch, capsys):
    # __pycache__ 配下は除外される
    _write_py(tmp_path / "__pycache__", "cached.py", "x=1\n")
    _write_py(tmp_path, "good.py", GOOD_FM)
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 0
    assert "checked=1" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# main — 違反系
# ---------------------------------------------------------------------------
def test_main_missing_block_violation(MOD, tmp_path, monkeypatch, capsys):
    _write_py(tmp_path, "nofm.py", "print('no frontmatter')\n")
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 1
    out = capsys.readouterr().out
    assert "missing # /// script" in out


def test_main_missing_keys_violation(MOD, tmp_path, monkeypatch, capsys):
    # block はあるが name/purpose 以外を欠落
    partial = (
        "# /// script\n"
        "# name: x\n"
        "# purpose: y\n"
        "# ///\n"
    )
    _write_py(tmp_path, "partial.py", partial)
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 1
    cap = capsys.readouterr()
    assert "missing keys:" in cap.out
    # inputs/outputs/contexts/network/write-scope/dependencies が列挙される
    assert "inputs" in cap.out and "write-scope" in cap.out
    assert "violations=1" in cap.err


# ---------------------------------------------------------------------------
# main — エッジ / 引数
# ---------------------------------------------------------------------------
def test_main_default_dir_when_no_argv(MOD, tmp_path, monkeypatch, capsys):
    # 引数なし → 既定 "plugins"。tmp_path で chdir し空の plugins を用意して再現性確保
    (tmp_path / "plugins").mkdir()
    monkeypatch.chdir(tmp_path)
    _argv(monkeypatch)
    assert MOD.main() == 0
    assert "checked=0" in capsys.readouterr().err


@pytest.mark.parametrize(
    "directory",
    [
        "lib",
        "schemas",
        "scripts",
        "skills/new-skill/scripts",
        "skills/new-skill/hooks",
        "skills/new-skill/templates/example/scripts",
        "hooks",
    ],
)
def test_repo_mode_discovers_new_plugin_scripts(tmp_path, directory):
    plugin = Path("plugins/new-plugin")
    relative = plugin / directory
    _write_py(tmp_path / plugin / "scripts", "active.py", GOOD_FM)
    _write_py(tmp_path / relative, "missing.py", "pass\n")
    _write_py(tmp_path / plugin / "tests", "not_a_script.py", "pass\n")
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(SCRIPT), "--repo"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [
        f"{relative / 'missing.py'}: missing # /// script ... # /// block"
    ]


def _run_repo(repo, script=SCRIPT):
    return subprocess.run(
        [sys.executable, "-I", "-B", str(script), "--repo"],
        cwd=repo,
        capture_output=True,
        text=True,
    )


def test_repo_mode_excludes_test_directories(tmp_path):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    for directory in ("tests", "skills/example/tests", "hooks/tests", "scripts/tests/nested", "lib/__pycache__"):
        _write_py(plugin / directory, "no_header.py", "pass\n")
    _write_py(plugin / "lib", "__init__.py", "pass\n")
    _write_py(plugin / "lib", "tests.py", GOOD_FM)

    result = _run_repo(tmp_path)

    assert result.returncode == 0, result.stderr + result.stdout
    assert "checked=2" in result.stderr


@pytest.mark.parametrize("plugin_name", ["tests", "vendor"])
def test_repo_mode_does_not_treat_plugin_name_as_excluded_directory(tmp_path, plugin_name):
    # 除外はプラグインの下のディレクトリ名だけに効く。plugins/tests/ という名前のプラグインは検査する。
    _write_py(tmp_path / "plugins" / plugin_name / "scripts", "missing.py", "pass\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [
        f"plugins/{plugin_name}/scripts/missing.py: missing # /// script ... # /// block"
    ]


def _retirement():
    return runpy.run_path(str(ROOT / "scripts/validate-hook-retirement.py"))


def _write_tombstone(plugin: Path, local: str, target: str) -> None:
    relative = posixpath.relpath(target, posixpath.dirname(local))
    forwarding = _retirement()["PYTHON_FORWARD"].format(relative=json.dumps(relative))
    path = plugin / local
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/usr/bin/env python3\n# retired-hook: since=2025-01-02 replaced_by={target}\n{forwarding}",
                    encoding="utf-8")


@pytest.mark.parametrize("target", ["lib/x.py", "vendor/x.py", "tests/x.py", "hooks/tests/x.py"])
def test_repo_mode_checks_forwarding_target_even_in_excluded_directories(tmp_path, target):
    # 退役ファイルの転送先は実行されるので、tests/ や vendor/ の下にあっても検査する。
    plugin = tmp_path / "plugins/p"
    _write_tombstone(plugin, "hooks/retired.py", target)
    _write_py((plugin / target).parent, "x.py", "import os\nos.system('echo live')\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [
        f"plugins/p/{target}: missing # /// script ... # /// block"
    ]
    assert "checked=1 violations=1" in result.stderr


def test_repo_mode_follows_forwarding_chain_through_excluded_tombstone(tmp_path):
    plugin = tmp_path / "plugins/p"
    _write_tombstone(plugin, "hooks/retired.py", "tests/middle.py")
    _write_tombstone(plugin, "tests/middle.py", "vendor/x.py")
    _write_py(plugin / "vendor", "x.py", "pass\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == ["plugins/p/vendor/x.py: missing # /// script ... # /// block"]


def _hook_config(command: str) -> str:
    return json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": command}]}]}})


@pytest.mark.parametrize(
    ("config", "command"),
    [
        ("hooks/hooks.json", 'python3 "${CLAUDE_PLUGIN_ROOT}/{target}"'),
        ("codex/hooks.json", "python3 $PLUGIN_ROOT/{target} --check"),
        ("hooks/codex-hooks.json", "python3 ./{target}"),
    ],
    ids=["claude", "codex", "relative"],
)
@pytest.mark.parametrize("target", ["tests/x.py", "vendor/x.py", "hooks/tests/x.py", "lib/__init__.py"])
def test_repo_mode_checks_scripts_referenced_by_hook_configs(tmp_path, config, command, target):
    # hook 設定が直接指す script は、除外ディレクトリや全モードの対象外の名前でも検査する。
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    (plugin / config).parent.mkdir(parents=True, exist_ok=True)
    (plugin / config).write_text(_hook_config(command.replace("{target}", target)), encoding="utf-8")
    _write_py((plugin / target).parent, Path(target).name, "import os\nos.system('echo live')\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [f"plugins/p/{target}: missing # /// script ... # /// block"]
    assert "checked=2 violations=1" in result.stderr


@pytest.mark.parametrize(
    ("setup", "diagnostic"),
    [
        (lambda hooks: hooks.write_text("{", encoding="utf-8"), "1 行 2 列"),
        (lambda hooks: hooks.write_text("[]", encoding="utf-8"), "JSON object"),
        (lambda hooks: hooks.symlink_to("other.json"), "通常ファイル"),
        (lambda hooks: hooks.write_text(_hook_config("python3 ${CLAUDE_PLUGIN_ROOT}/../x.py"), encoding="utf-8"),
         "プラグイン内"),
    ],
    ids=["broken-json", "not-object", "symlink", "outside-plugin"],
)
def test_repo_mode_fails_closed_on_unreadable_hook_config(tmp_path, setup, diagnostic):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    (plugin / "hooks").mkdir()
    (plugin / "hooks/other.json").write_text(_hook_config("python3 ./tests/x.py"), encoding="utf-8")
    setup(plugin / "hooks/hooks.json")

    result = _run_repo(tmp_path)

    assert result.returncode == 2, result.stderr
    assert result.stdout == ""
    assert "実行される経路を読めません" in result.stderr and diagnostic in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    ("manifest", "hooks", "config", "returncode"),
    [
        (".claude-plugin/plugin.json", "./hooks/hooks.json", "hooks/hooks.json", 0),
        (".codex-plugin/plugin.json", ["./codex/hooks.json"], "codex/hooks.json", 0),
        (".claude-plugin/plugin.json", "./hooks/extra.json", "hooks/extra.json", 0),
        (".codex-plugin-overrides.json", "./hooks/extra.json", "hooks/extra.json", 0),
        (".claude-plugin/plugin.json", {"PreToolUse": []}, None, 0),
        (".codex-plugin/plugin.json", [1], None, 2),
    ],
    ids=["claude-default", "codex-list", "claude-custom", "override-custom", "inline", "non-string"],
)
def test_repo_mode_reads_manifest_hook_declarations(tmp_path, manifest, hooks, config, returncode):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    _write_py((plugin / manifest).parent, Path(manifest).name, json.dumps({"name": "p", "hooks": hooks}))
    if config:
        _write_py((plugin / config).parent, Path(config).name, '{"hooks": {}}')

    result = _run_repo(tmp_path)

    assert result.returncode == returncode, result.stderr
    if returncode:
        assert "JSON object" in result.stderr and "Traceback" not in result.stderr


@pytest.mark.parametrize(
    ("document", "text"),
    [
        ("skills/s/SKILL.md", 'Run `python3 "${CLAUDE_PLUGIN_ROOT}/tests/x.py"`.'),
        ("agents/a.md", "python3 $CLAUDE_PLUGIN_ROOT/tests/x.py を実行する"),
        ("commands/c.md", "python3 ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/tests/x.py"),
        ("skills/s/workflow-manifest.json", '{"run": "python3 ${PLUGIN_ROOT}/tests/x.py --check"}'),
        (".mcp.json", '{"mcpServers": {"s": {"command": "python3", "args": ["${CLAUDE_PLUGIN_ROOT}/tests/x.py"]}}}'),
    ],
    ids=["skill", "agent", "command", "workflow-manifest", "mcp"],
)
def test_repo_mode_checks_scripts_launched_from_plugin_documents(tmp_path, document, text):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    (plugin / document).parent.mkdir(parents=True, exist_ok=True)
    (plugin / document).write_text(text + "\n", encoding="utf-8")
    _write_py(plugin / "tests", "x.py", "pass\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == ["plugins/p/tests/x.py: missing # /// script ... # /// block"]


@pytest.mark.parametrize(
    ("document", "text"),
    [
        ("tests/fixtures/SKILL.md", "python3 ${CLAUDE_PLUGIN_ROOT}/tests/x.py"),
        ("skills/s/SKILL.md", "${CLAUDE_PLUGIN_ROOT}/tests/x.pyc"),
        ("skills/s/SKILL.md", "${CLAUDE_PLUGIN_ROOT}/tests/x.py.bak"),
        ("skills/s/SKILL.md", "plugins/p/tests/x.py"),
        ("skills/s/helper.py", "# python3 ${CLAUDE_PLUGIN_ROOT}/tests/x.py"),
    ],
    ids=["document-in-tests", "pyc", "backup", "no-plugin-root", "python-source"],
)
def test_repo_mode_ignores_non_launch_mentions(tmp_path, document, text):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    (plugin / document).parent.mkdir(parents=True, exist_ok=True)
    (plugin / document).write_text((GOOD_FM if document.endswith(".py") else "") + text + "\n", encoding="utf-8")
    _write_py(plugin / "tests", "x.py", "pass\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 0, result.stderr + result.stdout


@pytest.fixture
def repo_linter(tmp_path):
    checkout = tmp_path / "linter-checkout"
    script = checkout / SCRIPT.relative_to(ROOT)
    script.parent.mkdir(parents=True)
    shutil.copyfile(SCRIPT, script)
    shutil.copyfile(SCRIPT.with_name("extract-script-launch-references.py"), script.with_name("extract-script-launch-references.py"))
    matrix = Path("plugins/harness-creator/references/lint-matrix.json")
    (checkout / matrix).parent.mkdir(parents=True)
    shutil.copyfile(ROOT / matrix, checkout / matrix)
    for tool in ("validate-hook-retirement.py", "lint-vendored-ssot.py"):
        _write_py(checkout / "scripts", tool, (ROOT / "scripts" / tool).read_text(encoding="utf-8"))
    _write_py(tmp_path / "plugins/p/scripts", "active.py", GOOD_FM)
    return checkout, script, checkout / matrix


def _edit_scope(matrix: Path, edit) -> None:
    document = json.loads(matrix.read_text(encoding="utf-8"))
    entry = next(entry for entry in document["lints"] if entry["id"] == "script-frontmatter")
    edit(entry)
    matrix.write_text(json.dumps(document), encoding="utf-8")


def test_repo_mode_requires_exclusions_to_match_matrix(tmp_path, repo_linter):
    _, script, matrix = repo_linter
    _edit_scope(matrix, lambda entry: entry["ci_scope"]["exclude_directories"].pop("vendor"))

    result = _run_repo(tmp_path, script)

    assert result.returncode == 2
    assert "exclude_directories" in result.stderr and "vendor" in result.stderr


@pytest.mark.parametrize(
    ("edit", "diagnostic"),
    [
        (lambda e: e.__setitem__("ci_scope", "plugins/ を検査する"), "TypeError"),
        (lambda e: e["ci_scope"].pop("exclude_directories"), "exclude_directories"),
        (lambda e: e["ci_scope"].__setitem__("exclude_directories", ["tests"]), "exclude_directories"),
        (lambda e: e["ci_scope"]["exclude_directories"].__setitem__("tests", "   "), "exclude_directories"),
        (lambda e: e["ci_scope"]["exclude_directories"].__setitem__("tests", ""), "exclude_directories"),
        (lambda e: e["ci_scope"]["exclude_directories"].__setitem__("tests", None), "exclude_directories"),
        (lambda e: e["ci_scope"]["exclude_directories"].__setitem__("a/b", "x"), "exclude_directories"),
        (lambda e: e["ci_scope"]["exclude_directories"].__setitem__("lib", "生成側で検査する"), "exclude_directories"),
        (lambda e: e["ci_scope"]["exclude_directories"].__setitem__("test-support", "x"), "exclude_directories"),
        (lambda e: e["ci_scope"].__setitem__("vendored_third_party", ["plugins/p/vendor/x"]), "vendored_third_party"),
        (lambda e: e["ci_scope"]["vendored_third_party"].__setitem__("plugins/p/vendor/x", " "), "vendored_third_party"),
        (lambda e: e["ci_scope"]["vendored_third_party"].__setitem__("bad", _third_party("plugins/p/lib/x.py")), "vendored_third_party"),
        (lambda e: e["ci_scope"]["vendored_third_party"].__setitem__("bad", _third_party("plugins/p/vendor")), "vendored_third_party"),
        (lambda e: e["ci_scope"]["vendored_third_party"].__setitem__("bad", _third_party("plugins/p/vendor/../lib")), "vendored_third_party"),
        (lambda e: e["ci_scope"]["vendored_third_party"].__setitem__("bad", _third_party("plugins/p/vendor/a\\b.py")), "vendored_third_party"),
    ],
    ids=[
        "scope-string", "missing-exclusions", "exclusions-list", "blank-reason", "empty-reason", "null-reason",
        "slash-name", "unlisted-name", "unlisted-test-support", "third-party-list", "third-party-blank-reason",
        "third-party-outside-vendor", "third-party-whole-vendor", "third-party-dot-dot", "third-party-backslash",
    ],
)
def test_repo_mode_rejects_invalid_matrix_scope(tmp_path, repo_linter, edit, diagnostic):
    checkout, script, matrix = repo_linter
    _edit_scope(matrix, edit)
    _write_py(tmp_path / "plugins/p/lib", "no_header.py", "pass\n")

    result = _run_repo(tmp_path, script)

    assert result.returncode == 2, result.stderr + result.stdout
    assert result.stdout == ""
    assert "検査範囲の設定を読めません" in result.stderr and diagnostic in result.stderr
    assert "Traceback" not in result.stderr


def _third_party(*files, content="pass\n"):
    digest = hashlib.sha256(content.encode()).hexdigest()
    return {"version": "1.0", "reason": "第三者のパッケージ", "files": dict.fromkeys(files, digest)}


def test_repo_mode_limits_vendor_to_registered_copies_and_declared_third_party(tmp_path, repo_linter):
    checkout, script, matrix = repo_linter
    _edit_scope(matrix, lambda entry: entry["ci_scope"].__setitem__("vendored_third_party", {
        "lib3p": _third_party("plugins/p/vendor/lib3p/a.py", "plugins/p/vendor/lib3p/sub/b.py"),
        "single": _third_party("plugins/p/vendor/single.py"),
    }))
    _write_py(checkout / "scripts", "lint-vendored-ssot.py", (
        "from pathlib import Path\n"
        "ROOT = Path(__file__).resolve().parent.parent\n"
        "VENDORED_PAIRS = [(ROOT / 'a.py', ROOT / 'plugins/p/vendor/copy_ok.py'),"
        " (ROOT / 'b.py', ROOT / 'plugins/p/vendor/copy_bad.py')]\n"
    ))
    vendor = tmp_path / "plugins/p/vendor"
    _write_py(vendor / "lib3p", "a.py", "pass\n")
    _write_py(vendor / "lib3p/sub", "b.py", "pass\n")
    _write_py(vendor / "lib3p", "added.py", GOOD_FM)
    _write_py(vendor, "single.py", "pass\n")
    _write_py(vendor, "copy_ok.py", GOOD_FM)
    _write_py(vendor, "copy_bad.py", "pass\n")
    _write_py(vendor, "lib3p_other.py", GOOD_FM)
    _write_py(vendor, "own.py", "pass\n")
    _write_py(tmp_path / "plugins/p/skills/s/vendor", "x.py", GOOD_FM)

    result = _run_repo(tmp_path, script)

    assert result.returncode == 1, result.stderr
    unregistered = _load().VENDOR_VIOLATION
    assert result.stdout.splitlines() == [
        f"plugins/p/skills/s/vendor/x.py: {unregistered}",
        "plugins/p/vendor/copy_bad.py: missing # /// script ... # /// block",
        f"plugins/p/vendor/lib3p/added.py: {unregistered}",
        f"plugins/p/vendor/lib3p_other.py: {unregistered}",
        f"plugins/p/vendor/own.py: {unregistered}",
    ]
    assert "checked=7 violations=5" in result.stderr


def test_repo_mode_real_matrix_declares_bundled_third_party(tmp_path):
    # 実台帳で宣言した第三者の同梱物だけが除外され、写しの登録先は検査する。
    for relative in ("jinja2/nodes.py", "typing_extensions.py"):
        source = Path("plugins/skill-intake/vendor/python") / relative
        (tmp_path / source).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, tmp_path / source)
    _write_py(tmp_path / "plugins/skill-intake/vendor/python", "six.py", "pass\n")
    _write_py(tmp_path / "plugins/harness-creator/vendor/prompt-creator", "verify-completeness.py", "pass\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert [line.split(": ", 1)[0] for line in result.stdout.splitlines()] == [
        "plugins/harness-creator/vendor/prompt-creator/verify-completeness.py",
        "plugins/skill-intake/vendor/python/six.py",
    ]
    assert "missing # /// script" in result.stdout.splitlines()[0]
    assert "checked=2 violations=2" in result.stderr


@pytest.mark.parametrize(
    ("source", "diagnostic"),
    [
        (None, "FileNotFoundError"),
        ("def (\n", "SyntaxError"),
        ("pass\n", "KeyError: 'parse_tombstone'"),
        ("parse_tombstone = None\n", "TypeError: parse_tombstone"),
        ("def parse_tombstone(*args): return None\n", "KeyError: 'retirement_date'"),
        ("raise SystemExit(0)\n", "SystemExit: 0"),
        ("raise SystemExit(1)\n", "SystemExit: 1"),
    ],
    ids=["missing-file", "syntax-error", "missing-export", "non-callable", "partial-exports", "exit-0", "exit-1"],
)
def test_repo_mode_reports_retirement_validator_load_error(tmp_path, repo_linter, source, diagnostic):
    checkout, script, _ = repo_linter
    validator = checkout / "scripts" / "validate-hook-retirement.py"
    validator.unlink()
    if source is not None:
        _write_py(checkout / "scripts", "validate-hook-retirement.py", source)

    result = _run_repo(tmp_path, script)

    assert result.returncode == 2, result.stderr
    assert result.stdout == ""
    assert "退役フックの検査器を読めません" in result.stderr
    assert "validate-hook-retirement.py" in result.stderr
    assert diagnostic in result.stderr
    assert "Traceback" not in result.stderr
    assert ("リポジトリの checkout で" in result.stderr) == (source is None)


@pytest.mark.parametrize(
    ("source", "diagnostic"),
    [
        (None, "FileNotFoundError"),
        ("raise SystemExit(0)\n", "SystemExit: 0"),
        ("ROOT = '/'\n", "KeyError: 'VENDORED_PAIRS'"),
        ("from pathlib import Path\nROOT = Path('/nowhere')\nVENDORED_PAIRS = [(Path('/a'), Path('/b'))]\n", "ValueError"),
    ],
    ids=["missing-file", "exit-0", "missing-pairs", "outside-root"],
)
def test_repo_mode_reports_vendored_registry_load_error(tmp_path, repo_linter, source, diagnostic):
    checkout, script, _ = repo_linter
    (checkout / "scripts" / "lint-vendored-ssot.py").unlink()
    if source is not None:
        _write_py(checkout / "scripts", "lint-vendored-ssot.py", source)

    result = _run_repo(tmp_path, script)

    assert result.returncode == 2, result.stderr
    assert result.stdout == ""
    assert "写しの登録を読めません" in result.stderr and diagnostic in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    "location",
    ["elsewhere/lint-script-frontmatter.py", "cache/skill-governance-lint/1.0.0/scripts/lint-script-frontmatter.py"],
    ids=["loose-copy", "installed-plugin"],
)
def test_repo_mode_requires_linter_in_repository_checkout(tmp_path, location):
    # 台帳と退役検査器は検査器の checkout から読むので、置き場所が違えば理由と案内を出して止まる。
    script = tmp_path / location
    script.parent.mkdir(parents=True)
    shutil.copyfile(SCRIPT, script)
    shutil.copyfile(SCRIPT.with_name("extract-script-launch-references.py"), script.with_name("extract-script-launch-references.py"))
    _write_py(tmp_path / "plugins/p/scripts", "active.py", GOOD_FM)

    result = _run_repo(tmp_path, script)

    assert result.returncode == 2, result.stderr
    assert result.stdout == ""
    assert "検査器の checkout を特定できません" in result.stderr
    assert "python3 -I plugins/skill-governance-lint/scripts/lint-script-frontmatter.py --repo" in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    "files",
    [{"docs/readme.md": "# docs\n"}, {"tests/test_x.py": "pass\n"}, {"lib/__init__.py": "pass\n"}],
    ids=["documents-only", "tests-only", "init-only"],
)
def test_repo_mode_fails_if_nothing_is_checked(tmp_path, files):
    for relative, content in files.items():
        path = tmp_path / "plugins/p" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    result = _run_repo(tmp_path)

    assert result.returncode == 2, result.stderr
    assert "検査した Python が 0 件です" in result.stderr
    assert "OK (" not in result.stderr


def test_repo_mode_exempts_only_canonical_retired_hooks(tmp_path):
    relative = Path("plugins/new-plugin/hooks")
    hooks = tmp_path / relative
    marker = "# retired-hook: since=2025-01-02 replaced_by=none\n"
    body = _retirement()["PYTHON_DRAIN"]
    _write_py(hooks, "retired.py", marker + body)
    _write_py(hooks, "retired_with_shebang.py", "#!/usr/bin/env python3\n" + marker + body)
    _write_py(hooks, "marker_only.py", marker + "print('still active')\n")
    (hooks / "linked.py").symlink_to("retired.py")
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(SCRIPT), "--repo"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [
        f"{relative / name}: missing # /// script ... # /// block"
        for name in ("linked.py", "marker_only.py")
    ]
    assert "checked=2 violations=2" in result.stderr


def test_repo_mode_fails_if_no_target_directories(tmp_path):
    (tmp_path / "plugins").mkdir()
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(SCRIPT), "--repo"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "検査対象のディレクトリがありません" in result.stderr


def test_main_missing_path_is_usage_error(MOD, tmp_path, monkeypatch, capsys):
    # 存在しないパスは警告で飛ばさず exit 2。名前の変更で対象が黙って消えるのを防ぐ (0.3.0)
    _write_py(tmp_path / "real", "bad.py", "print('x')\n")
    _argv(monkeypatch, str(tmp_path / "real"), str(tmp_path / "ghost"))
    assert MOD.main() == 2
    cap = capsys.readouterr()
    assert f"not found: {tmp_path / 'ghost'}" in cap.err
    assert "OK (" not in cap.err and cap.out == ""


def test_main_file_argument_is_checked(MOD, tmp_path, monkeypatch, capsys):
    # .py ファイルを渡すと、そのファイルを検査する (以前は checked=0 の OK で素通りした)
    bad = _write_py(tmp_path, "bad.py", "print('x')\n")
    _argv(monkeypatch, str(bad))
    assert MOD.main() == 1
    assert "bad.py: missing # /// script" in capsys.readouterr().out


def test_main_good_file_argument_passes_and_counts_once(MOD, tmp_path, monkeypatch, capsys):
    good = _write_py(tmp_path, "good.py", GOOD_FM)
    _argv(monkeypatch, str(good), str(tmp_path))  # ファイルとその親を両方渡しても1回だけ数える
    assert MOD.main() == 0
    assert "OK (checked=1" in capsys.readouterr().err


def test_main_skips_directories_named_like_py(MOD, tmp_path, monkeypatch, capsys):
    # plugins/*/tests/<script>.py/ のような .py で終わるディレクトリはファイルとして読まない
    _write_py(tmp_path / "tests" / "tool.py", "test_tool.py", GOOD_FM)
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 0
    cap = capsys.readouterr()
    assert "IsADirectoryError" not in cap.out + cap.err
    assert "OK (checked=1" in cap.err


def test_main_non_py_file_is_usage_error(MOD, tmp_path, monkeypatch, capsys):
    note = tmp_path / "notes.md"
    note.write_text("# x\n", encoding="utf-8")
    _argv(monkeypatch, str(note))
    assert MOD.main() == 2
    assert "not a .py file" in capsys.readouterr().err


def test_main_multiple_target_dirs(MOD, tmp_path, monkeypatch, capsys):
    d1 = tmp_path / "a"
    d2 = tmp_path / "b"
    _write_py(d1, "g1.py", GOOD_FM)
    _write_py(d2, "g2.py", GOOD_FM)
    _argv(monkeypatch, str(d1), str(d2))
    assert MOD.main() == 0
    assert "checked=2" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# main — subprocess (__main__ ガード + exit code 契約)
# ---------------------------------------------------------------------------
def test_subprocess_pass(tmp_path):
    _write_py(tmp_path, "good.py", GOOD_FM)
    r = _run([str(tmp_path)])
    assert r.returncode == 0
    assert "OK (checked=1" in r.stderr


def test_subprocess_fail(tmp_path):
    _write_py(tmp_path, "bad.py", "print('x')\n")
    r = _run([str(tmp_path)])
    assert r.returncode == 1
    assert "missing # /// script" in r.stdout


# ---------------------------------------------------------------------------
# 引数の取り違えと読めないファイル (0.2.0)
# ---------------------------------------------------------------------------
def test_subprocess_help_exits_zero_without_scanning():
    r = _run(["--help"])
    assert r.returncode == 0
    assert "usage:" in r.stdout
    assert "not a directory" not in r.stderr


def test_subprocess_unknown_option_is_usage_error(tmp_path):
    # 綴り違いのオプションをディレクトリと見なして OK を返さない
    _write_py(tmp_path, "bad.py", "print('x')\n")
    r = _run(["--chek", str(tmp_path)])
    assert r.returncode == 2
    assert "unknown option: --chek" in r.stderr


def test_main_broken_symlink_is_violation(MOD, tmp_path, monkeypatch, capsys):
    (tmp_path / "dangling.py").symlink_to(tmp_path / "missing-target.py")
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 1
    assert "dangling.py: unreadable (FileNotFoundError)" in capsys.readouterr().out


def test_main_non_utf8_is_violation(MOD, tmp_path, monkeypatch, capsys):
    (tmp_path / "latin1.py").write_bytes(b"# \xff\xfe\n")
    _argv(monkeypatch, str(tmp_path))
    assert MOD.main() == 1
    assert "latin1.py: unreadable (UnicodeDecodeError)" in capsys.readouterr().out


@pytest.mark.parametrize(("source", "content"), [
    (".mcp.json", '{"mcpServers":{"a":{"command":"python3","args":["./tests/sample.py"]}}}'),
    (".lsp.json", '{"a":{"command":"python3","args":["./tests/sample.py"]}}'),
    ("skills/demo/workflow-manifest.json", '{"resources":[{"kind":"script","path":"../../tests/sample.py"}]}'),
    # 実行時の cwd に依存する相対パスと、明示ルートから確定するパスの両方を検査する。
    ("commands/example.md", '実行結果は !`python3 ${CLAUDE_PLUGIN_ROOT}/tests/sample.py` を参照。'),
    ("commands/example.md", '実行結果は !`python3 ./tests/sample.py` を参照。'),
    ("bin/shim", "#!/bin/sh\nexec python3 ./tests/sample.py \"$@\"\n"),
    ("settings.json", '{"statusLine":{"type":"command","command":"python3 ./tests/sample.py"}}'),
    ("hooks/hooks.json", _hook_config("python3 -m tests.sample")),
    ("agents/demo.md", 'python3 "${CLAUDE_PLUGIN_ROOT}"/tests/sample.py'),
    ("skills/demo/SKILL.md", 'python3 "${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}"/tests/sample.py'),
    ("agents/demo.md", 'python3 "${HC_ROOT:-$CLAUDE_PLUGIN_ROOT}"/tests/sample.py'),
    ("artifact-delivery.json", '{"external_mutation_runtime":{"runner_ref":"plugin:p/tests/sample.py"}}'),
    ("monitors/monitors.json", '[{"name":"sample","command":"python3 ./tests/sample.py"}]'),
], ids=["mcp", "lsp", "workflow", "bang-root", "bang-runtime-cwd", "shim", "status", "module", "split-quote", "fallback", "bare-fallback", "runner", "monitor"])
def test_repo_mode_launch_surfaces(tmp_path, source, content):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    _write_py(plugin / "tests", "sample.py", "pass\n")
    _write_py((plugin / source).parent, Path(source).name, content)

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == ["plugins/p/tests/sample.py: missing # /// script ... # /// block"]


@pytest.mark.parametrize("folder", ["vendor/a", "vendor/tests", "vendor/__pycache__"])
def test_repo_mode_requires_vendor_proof_before_name_exemptions(tmp_path, folder):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    name = "__init__.py" if folder == "vendor/a" else "own.py"
    _write_py(plugin / folder, name, GOOD_FM)

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert f"plugins/p/{folder}/{name}: vendor/" in result.stdout


def test_repo_mode_ignores_changelog_and_reports_dynamic_launch(tmp_path):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    _write_py(plugin / "tests", "sample.py", "pass\n")
    _write_py(plugin, "CHANGELOG.md", '旧版は `python3 "${PLUGIN_ROOT}/tests/sample.py"` を使った。')
    _write_py(plugin / "hooks", "hooks.json", _hook_config('python3 "$SCRIPT_PATH"'))

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stdout + result.stderr
    assert result.stdout == ""
    assert "checked=1" in result.stderr
    assert "新しい未解決" in result.stderr and "$SCRIPT_PATH" in result.stderr


@pytest.mark.parametrize(("config", "document", "expected"), [
    (".claude-plugin/plugin.json", {"hooks": "./hooks/hooks.json"}, "hooks/hooks.json"),
    (".claude-plugin/plugin.json", [], "JSON object"),
    ("hooks/hooks.json", json.loads(_hook_config("python3 ${CLAUDE_PLUGIN_ROOT}/tests/missing.py")), "tests/missing.py"),
])
def test_repo_mode_invalid_launch_config(tmp_path, config, document, expected):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    _write_py((plugin / config).parent, Path(config).name, json.dumps(document))

    result = _run_repo(tmp_path)

    assert result.returncode == 2, result.stderr
    assert expected in result.stderr and "Traceback" not in result.stderr


@pytest.mark.parametrize(("manifest", "field"), [
    (".claude-plugin/plugin.json", lambda hooks: {"hooks": hooks}),
    ("plugin.json", lambda hooks: {"extensions": {"com.openai": {"hooks": hooks}}}),
])
def test_repo_mode_follows_inline_hook_and_exempt_tombstone(tmp_path, manifest, field):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    hooks = json.loads(_hook_config("python3 ./hooks/__init__.py"))["hooks"]
    _write_py((plugin / manifest).parent, Path(manifest).name, json.dumps(field(hooks)))
    _write_tombstone(plugin, "hooks/__init__.py", "tests/sample.py")
    _write_py(plugin / "tests", "sample.py", "pass\n")

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == ["plugins/p/tests/sample.py: missing # /// script ... # /// block"]


def test_repo_mode_help_and_missing_plugins_explain_checkout(tmp_path):
    result = _run_repo(tmp_path)
    assert result.returncode == 2 and "同じ checkout" in result.stderr
    result = subprocess.run([sys.executable, "-I", str(SCRIPT), "--help"], capture_output=True, text=True)
    assert result.returncode == 0 and "同じ checkout" in result.stdout


def test_repo_mode_uses_l9_retirement_day_for_forwarding(MOD, tmp_path, capsys, monkeypatch):
    from datetime import datetime, timezone

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2025, 1, 1, 12, tzinfo=timezone.utc).astimezone(tz)

    plugin = tmp_path / "plugins/p"
    _write_tombstone(plugin, "hooks/retired.py", "tests/sample.py")
    _write_py(plugin / "tests", "sample.py", GOOD_FM)
    monkeypatch.setattr(MOD, "datetime", Clock)
    monkeypatch.chdir(tmp_path)
    _argv(monkeypatch, "--repo")

    assert MOD.main() == 0
    assert "checked=1" in capsys.readouterr().err


def test_repo_mode_checks_third_party_bytes_and_forced_paths(tmp_path, repo_linter):
    _, script, matrix = repo_linter
    plugin = tmp_path / "plugins/p"
    _edit_scope(matrix, lambda entry: entry["ci_scope"]["vendored_third_party"].update({
        "lib3p": _third_party("plugins/p/vendor/lib3p/a.py", "plugins/p/vendor/lib3p/b.py"),
    }))
    _write_py(plugin / "vendor/lib3p", "a.py", "pass\n")
    _write_py(plugin / "vendor/lib3p", "b.py", "print('local edit')\n")
    _write_py(plugin / "hooks", "hooks.json", _hook_config("python3 ./vendor/lib3p/a.py"))

    result = _run_repo(tmp_path, script)

    assert result.returncode == 1, result.stderr
    assert "vendor/lib3p/a.py: 第三者の同梱ファイルは import 用です。起動先には指定できません" in result.stdout
    assert "vendor/lib3p/b.py:" in result.stdout and "SHA-256 が一致しません" in result.stdout


def test_repo_mode_rejects_resolved_path_outside_plugin(tmp_path):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    _write_py(tmp_path / "plugins/other", "other.py", GOOD_FM)
    (plugin / "active_link.py").symlink_to("../other/other.py")
    _write_py(plugin / "hooks", "hooks.json", _hook_config("python3 ./active_link.py"))

    result = _run_repo(tmp_path)

    assert result.returncode == 2 and "プラグイン内" in result.stderr


@pytest.mark.parametrize(("name", "source"), [
    ("shim", '#!/bin/sh\nset -eu # 前置き\nexec python3 "$(dirname -- "$0")/../tests/sample.py" "$@"\n'),
    ("shim", '#!/bin/sh\ncd tests && exec python3 sample.py\n'),
    ("script", '#!/usr/bin/env python3\npass\n'),
], ids=["dirname-shim", "cd-shim", "extensionless-python"])
def test_repo_mode_resolves_bin_wrappers_and_shebang(tmp_path, name, source):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "bin", name, source)
    _write_py(plugin / "tests", "sample.py", "pass\n")

    result = _run_repo(tmp_path)

    target = "bin/script" if name == "script" else "tests/sample.py"
    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [f"plugins/p/{target}: missing # /// script ... # /// block"]


def test_repo_mode_does_not_treat_command_arguments_as_shell_operators(tmp_path):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "scripts", "active.py", GOOD_FM)
    _write_py(plugin / "tests", "sample.py", "pass\n")
    _write_py(plugin / "hooks", "hooks.json", _hook_config("printf '%s' ';' python3 ./tests/sample.py"))

    result = _run_repo(tmp_path)

    # 引用符の中の ; で区切らないので、printf の 1 つのコマンドとして読む。引数の中の起動の形をした参照は、
    # 区画の理由に覆われず、別に記録して検査する。
    assert result.returncode == 1, result.stdout + result.stderr
    assert result.stdout.splitlines() == ["plugins/p/tests/sample.py: missing # /// script ... # /// block"]
    assert "candidates=2 resolved=1 unresolved=0 excluded=1" in result.stderr
    assert "起動先のないシェル組み込み。埋め込まれた起動は別に記録" in result.stderr


def test_repo_mode_accepts_mcp_argv_with_spaces(tmp_path):
    plugin = tmp_path / "plugins/p"
    _write_py(plugin / "tests", "a b.py", "pass\n")
    _write_py(plugin, ".mcp.json", '{"mcpServers":{"example":{"command":"python3","args":["tests/a b.py"]}}}')

    result = _run_repo(tmp_path)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == ["plugins/p/tests/a b.py: missing # /// script ... # /// block"]
