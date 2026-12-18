"""共通のヘッダー規約と、スクリプト単位の外部依存の宣言を検査する。"""

import ast
import re
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

if sys.version_info >= (3, 11):
    import tomllib
else:
    # pytest の Python 3.10 向け依存。TOML を読めない環境では検査を失敗させる。
    import tomli as tomllib


PLUGIN = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN / "scripts"
LINTER = PLUGIN.parent / "skill-governance-lint/scripts/lint-script-frontmatter.py"
RETIREMENT_CHECK = PLUGIN.parents[1] / "scripts/validate-hook-retirement.py"
IS_RETIRED_HOOK = runpy.run_path(str(RETIREMENT_CHECK))["is_retired_hook"]


def active_scripts(plugin: Path) -> list[Path]:
    directories = [plugin / "scripts", plugin / "hooks", *(plugin / "skills").glob("*/scripts")]
    return sorted(
        path for directory in directories
        for path in directory.rglob("*.py")
        if path.is_file() and path.name != "__init__.py" and "__pycache__" not in path.parts
        and not IS_RETIRED_HOOK(path, plugin)
    )


SCRIPT_PATHS = active_scripts(PLUGIN)
LOCAL_MODULES = {path.stem for path in SCRIPT_PATHS}
PACKAGE_BY_MODULE = {"yaml": "PyYAML"}


def test_only_valid_retirements_are_excluded_from_metadata_checks(tmp_path):
    source = PLUGIN / "hooks/hook-guard-skillgen.py"
    hooks = tmp_path / "skill-intake/hooks"
    hooks.mkdir(parents=True)
    retired = hooks / "other-hook.py"
    restored = hooks / source.name
    malformed = hooks / "malformed-hook.py"
    retired.write_bytes(source.read_bytes())
    restored.write_text("print('active')\n", encoding="utf-8")
    malformed.write_bytes(retired.read_bytes() + b"print('active')\n")

    assert active_scripts(hooks.parent) == sorted([restored, malformed])


def test_scripts_pass_shared_frontmatter_lint():
    result = subprocess.run([sys.executable, "-I", "-B", str(LINTER), *map(str, SCRIPT_PATHS)],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_post_publish_notify_declares_its_local_keychain_helper():
    script = SCRIPTS / "post_publish_notify.py"
    extract_frontmatter = runpy.run_path(str(LINTER))["extract_frontmatter"]
    metadata = extract_frontmatter(script.read_text(encoding="utf-8"))
    helper = runpy.run_path(str(script))["KEYCHAIN_SCRIPT"]
    assert ast.literal_eval(metadata["local-dependencies"]) == [helper.relative_to(PLUGIN).as_posix()]
    assert helper.is_file()


@pytest.mark.parametrize("path", SCRIPT_PATHS, ids=lambda path: str(path.relative_to(PLUGIN)))
def test_script_dependencies_match_external_imports(path):
    source = path.read_text(encoding="utf-8")
    header = re.match(r"\A(?:#![^\n]*\n)?# /// script\n(?P<body>.*?)^# ///$", source, re.M | re.S)
    assert header, "ファイル先頭に script ヘッダーが必要"
    header_body = header["body"]
    if re.search(r"^# dependencies\s*=", header_body, re.M):
        metadata = tomllib.loads("\n".join(line.removeprefix("# ") for line in header_body.splitlines()))
        declarations = metadata["dependencies"]
    else:
        # 同期元を持つ共有スクリプトはリポジトリの従来書式を使う。
        legacy = re.search(r"^# dependencies:\s*(\[[^\n]*\])$", header_body, re.M)
        assert legacy, "ヘッダーに dependencies が必要"
        declarations = ast.literal_eval(legacy[1])

    imports = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imports.add(node.module.split(".")[0])
    external = imports - LOCAL_MODULES - sys.stdlib_module_names
    expected = {canonicalize_name(PACKAGE_BY_MODULE.get(name, name)) for name in external}
    declared = {canonicalize_name(Requirement(requirement).name) for requirement in declarations}
    assert len(declared) == len(declarations)
    assert declared == expected
