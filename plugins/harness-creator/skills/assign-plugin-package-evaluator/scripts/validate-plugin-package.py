#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["PyYAML>=6.0"]
# [tool.harness]
# metadata = '''
# name: validate-plugin-package
# purpose: 1 つの plugin を PKG-002〜008 と PKG-014 で検査し、findings JSON を出す（読むだけで書かない。--output だけ書く）
# inputs:
#   - argv: [--check pkg-002..pkg-008|pkg-014|all] (--plugin-dir DIR | --plugin NAME [--plugins-root DIR]) [--output PATH|-]
#   - env: CLAUDE_PLUGIN_ROOT（--plugin-dir も --plugin も無いときの検査対象）
#   - files: <plugin>/.claude-plugin/plugin.json, references/package-contract.json, skills/*/SKILL.md, agents/, hooks/, scripts/, settings/*.json
# outputs:
#   - stdout: findings JSON（--output - のとき）
#   - stderr: 入力エラーの説明
#   - exit: 0=全 pass か not_applicable / 1=fail あり / 2=入力エラー（plugin ディレクトリが無い・--check が不正・読み書きできない）
# contexts: [C, E]
# network: false
# write-scope: --output に渡したファイルだけ
# dependencies: [PyYAML>=6.0]
# requires-python: ">=3.9"
# '''
# ///
"""PKG-002〜008 / PKG-014 sub-check 実装。

正本仕様: installers/doc/ClaudeCodeスキルの設計書/36-plugin-package-harness-contract.md
findings schema: ../schemas/findings.schema.json

PKG-007 の YAML 宣言検査は PyYAML>=6.0 を使う。単独実行は uv run で依存を解決できる。
python3 で直接実行する場合は PyYAML を事前にインストールする。依存不足・読取不能は exit 2。
不正な YAML・script_refs の型違反は PKG-007 finding (exit 1) として返す。

使い方:
  uv run validate-plugin-package.py --check pkg-007 --plugin-dir <plugin-dir>
  python3 validate-plugin-package.py --check pkg-002 --plugin harness-creator
  python3 validate-plugin-package.py --check all --plugin harness-creator

exit codes:
  0  全 PKG check pass または not_applicable
  1  1 件以上 fail
  2  入力エラー (plugin ディレクトリが無い・--check が不正・検査対象や --output を読み書きできない)。
     findings の schema 検証はこの script ではしない (../schemas/findings.schema.json は出力の契約)

run_id は findings.schema.json の pattern (pkg-validate-<plugin>-<YYYYMMDD>-<3桁>) に従う。日付までしか
持たないので、同じ日の run を区別するには pkg_checks[*].last_run_at を見る。
"""

from __future__ import annotations
import argparse
import ast
import hashlib
import json
import posixpath
import os
import re
import shlex
import sys
from datetime import date, datetime, timezone
from pathlib import Path

def _default_plugins_root() -> Path:
    env_plugin = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if env_plugin:
        return Path(env_plugin).expanduser().resolve().parent
    return Path(__file__).resolve().parents[5] / "plugins"


def _resolve_plugin_dir(plugin: str | None, plugin_dir: str | None, plugins_root: str | None) -> Path | None:
    if plugin_dir:
        return Path(plugin_dir).expanduser().resolve()
    env_plugin = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if env_plugin and (not plugin or Path(env_plugin).name == plugin):
        return Path(env_plugin).expanduser().resolve()
    if plugin:
        root = Path(plugins_root).expanduser().resolve() if plugins_root else _default_plugins_root()
        return root / plugin
    return None

PKG_IDS = [
    "PKG-002", "PKG-003", "PKG-004", "PKG-005", "PKG-006", "PKG-007", "PKG-008",
    "PKG-014",
]

SKILL_FRONTMATTER_REQUIRED = {"name", "description", "kind"}
SKILL_FRONTMATTER_RECOMMENDED = {"responsibility_refs", "schema_refs", "manifest"}
COMPLETENESS_CATEGORIES = {"responsibility_refs": "prompts", "schema_refs": "schemas", "manifest": "manifest"}
PLUGIN_JSON_REQUIRED = {"name", "version", "description"}
PACKAGE_CONTRACT_REQUIRED = {"package_mode", "entry_points"}
# ../../ref-pkg-contract/schemas/package-contract.schema.json と ../schemas/findings.schema.json の
# package_mode の enum と同じ (一致は test で固定している)
PACKAGE_MODES = ("bundle", "skill-only")
SKILL_KINDS = {"run", "ref", "assign", "wrap", "delegate"}
LOOP_KINDS = {"run", "wrap", "delegate"}
KNOWN_COMBINATORS = {
    "with-run", "with-ref", "with-assign-generator", "with-assign-evaluator",
    "with-wrap", "with-delegate", "with-goal-seek", "with-feedback-contract",
    "with-evaluator", "with-hooks", "with-subagent", "with-knowledge",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_YAML_QUOTE_OR_COMMENT = re.compile(r"""'(?:[^']|'')*'|"(?:[^"\\]|\\.)*"|(?<!\S)#.*$""")
# hook command が plugin root 経由で hooks/ の外を指す token (例: "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/x.py")。
_WIRED_HOOK_SCRIPT = re.compile(r"PLUGIN_ROOT[^/\s\"']*/(?P<path>[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.(?:py|sh))")
# 単独配布でも使えるようここに置き、リポジトリの退役検査の MARKER との一致をテストする。


def _strip_yaml_comment(value: str) -> str:
    for match in _YAML_QUOTE_OR_COMMENT.finditer(value):
        if match.group(0).startswith("#"):
            return value[:match.start()].rstrip()
    return value.strip()


def parse_frontmatter(text: str) -> dict | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end < 0:
        return None
    block = text[4:end]
    result: dict = {}
    current_key = None
    for line in block.splitlines():
        m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), _strip_yaml_comment(m.group(2))
            result[key] = val
            current_key = key
        elif line.strip().startswith("- ") and current_key:
            if not isinstance(result[current_key], list):
                result[current_key] = []
            result[current_key].append(_strip_yaml_comment(line.strip()[2:]))
    return result


def _unquote(value: object) -> str:
    text = str(value).strip() if value is not None else ""
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {'"', "'"}:
        return text[1:-1].strip()
    return text


def _as_list(value: object) -> list[str]:
    """Minimal YAML list normalizer (block list / inline flow list / scalar)."""
    if isinstance(value, list):
        raw = value
    else:
        text = _unquote(value)
        if text.startswith("[") and text.endswith("]"):
            raw = text[1:-1].split(",")
        else:
            raw = [text]
    return [item for item in (_unquote(v) for v in raw) if item and item != "[]"]


def _str_list(value: object) -> list[str]:
    """JSON の配列から文字列だけを返す。配列でなければ空 (型の崩れで TypeError にしない)。"""
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def is_import_only_support_module(path: Path) -> bool:
    """宣言だけの .py を除外する。未知の実行文・構文不正は除外しない。

    単純/注釈付き代入は宣言として扱うが AugAssign は実行文とする。
    optional import と TYPE_CHECKING は許可した宣言だけを含む場合に限る。
    関数・class の内部までは entry point 判定の対象にしない。
    """
    if path.suffix != ".py":
        return False
    if not path.stem.isidentifier():
        return False
    text = path.read_text(encoding="utf-8", errors="ignore")
    if text.startswith("#!"):
        return False
    try:
        body = ast.parse(text).body
    except (SyntaxError, ValueError):
        return False

    def declarations(nodes: list[ast.stmt], *, allow_pass: bool = False) -> bool:
        for node in nodes:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef,
                                 ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            if allow_pass and isinstance(node, ast.Pass):
                continue
            if isinstance(node, ast.If) and (
                isinstance(node.test, ast.Name) and node.test.id == "TYPE_CHECKING"
                or isinstance(node.test, ast.Attribute) and node.test.attr == "TYPE_CHECKING"
                and isinstance(node.test.value, ast.Name) and node.test.value.id == "typing"
            ):
                if declarations(node.body, allow_pass=True) and declarations(node.orelse, allow_pass=True):
                    continue
            if isinstance(node, ast.Try) and node.handlers and all(
                isinstance(handler.type, ast.Name) and handler.type.id == "ImportError"
                and declarations(handler.body, allow_pass=True) for handler in node.handlers
            ) and all(isinstance(item, (ast.Import, ast.ImportFrom)) for item in node.body) and not node.finalbody:
                if declarations(node.orelse, allow_pass=True):
                    continue
            return False
        return True

    return declarations(body)


def _parse_completeness_exemptions(fm: dict) -> dict[str, str]:
    """Parse only reasoned ``<category>: <reason>`` exemptions.

    An empty category, an empty reason, or a decorative scalar does not exempt
    PKG-004. This matches lint-skill-completeness.py's fail-closed contract.
    """
    exemptions: dict[str, str] = {}
    for item in _as_list(fm.get("completeness_exempt")):
        match = re.match(r"^([a-z]+)\s*[:：]\s*(\S.*)$", item)
        if match:
            exemptions[match.group(1)] = match.group(2).strip()
    return exemptions


def _frontmatter_block(text: str) -> str | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    return None if end < 0 else text[4:end]


def _nested_mapping_block(frontmatter: str, key: str) -> str | None:
    """Return the indented YAML block below a top-level mapping key."""
    lines = frontmatter.splitlines()
    for idx, line in enumerate(lines):
        if re.match(rf"^{re.escape(key)}:\s*(?:#.*)?$", line):
            nested: list[str] = []
            for candidate in lines[idx + 1:]:
                if candidate and not candidate[0].isspace():
                    break
                nested.append(candidate)
            return "\n".join(nested)
    return None


def _mapping_scalar(block: str | None, key: str) -> str:
    if block is None:
        return ""
    lines = [line for line in block.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    indentation = min((len(line) - len(line.lstrip()) for line in lines), default=0)
    for line in lines:
        match = re.match(rf"^ {{{indentation}}}{re.escape(key)}:[ \t]*(.*)$", line)
        if match:
            return _unquote(_strip_yaml_comment(match.group(1)))
    return ""


def _load_json_object(path: Path) -> dict | None:
    """JSON object を読む。壊れた JSON と object でない JSON は None（検査の fail として扱う）。

    読めない・非 UTF-8 は OSError・UnicodeDecodeError のまま上げ、main が exit 2 にする。
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def load_plugin_json(plugin_dir: Path) -> dict | None:
    pj = plugin_dir / ".claude-plugin" / "plugin.json"
    if not pj.exists():
        return None
    return _load_json_object(pj)


def load_package_contract(plugin_dir: Path) -> dict | None:
    pc = plugin_dir / "references" / "package-contract.json"
    if not pc.exists():
        return None
    return _load_json_object(pc)


def get_package_mode(plugin_dir: Path) -> str:
    """検査に使う package_mode。範囲外の値は bundle として全 check を流す (PKG-002 が fail にする)。

    範囲外の値を素通しすると、typo 1 つで skill-only の not_applicable にも落ちず、出力の
    package_mode が findings.schema.json の enum を外れる。
    """
    pc = load_package_contract(plugin_dir)
    if pc and "package_mode" in pc:
        mode = pc["package_mode"]
    else:
        pj = load_plugin_json(plugin_dir)
        if not (pj and "package_mode" in pj):
            return "skill-only"
        mode = pj["package_mode"]
    return mode if mode in PACKAGE_MODES else "bundle"


def make_finding(pkg_id: str, idx: int, location: str, evidence: str,
                 severity: str = "P0", suggested_fix: str = "",
                 auto_fixable: bool = False) -> dict:
    num = pkg_id.split("-")[1]
    return {
        "id": f"F-PKG{num}-{idx:03d}",
        "pkg_id": pkg_id,
        "severity": severity,
        "location": location,
        "evidence": evidence,
        "suggested_fix": suggested_fix,
        "auto_fixable": auto_fixable,
    }


def check_pkg_002(plugin_dir: Path) -> list[dict]:
    findings: list[dict] = []
    pj = load_plugin_json(plugin_dir)
    if pj is None:
        findings.append(make_finding(
            "PKG-002", 1,
            f"{plugin_dir}/.claude-plugin/plugin.json",
            "plugin.json が存在しないか、JSON の object として読めない",
            suggested_fix="plugin.json を新規作成し PLUGIN_JSON_REQUIRED キーを揃える"))
        return findings
    missing = PLUGIN_JSON_REQUIRED - pj.keys()
    for idx, key in enumerate(sorted(missing), 1):
        findings.append(make_finding(
            "PKG-002", idx,
            f"{plugin_dir}/.claude-plugin/plugin.json",
            f"必須キー欠落: {key}",
            suggested_fix=f"plugin.json に {key} を追加"))
    contract = load_package_contract(plugin_dir)
    start_idx = len(findings) + 1
    if contract is None:
        findings.append(make_finding(
            "PKG-002", start_idx,
            f"{plugin_dir}/references/package-contract.json",
            "package-contract.json が存在しないか、JSON の object として読めない",
            suggested_fix="references/package-contract.json に package_mode と entry_points を追加"))
        return findings
    missing_contract = PACKAGE_CONTRACT_REQUIRED - contract.keys()
    for offset, key in enumerate(sorted(missing_contract), start_idx):
        findings.append(make_finding(
            "PKG-002", offset,
            f"{plugin_dir}/references/package-contract.json",
            f"package contract 必須キー欠落: {key}",
            suggested_fix=f"references/package-contract.json に {key} を追加"))
    if "package_mode" in contract and contract["package_mode"] not in PACKAGE_MODES:
        findings.append(make_finding(
            "PKG-002", len(findings) + 1,
            f"{plugin_dir}/references/package-contract.json#package_mode",
            f"package_mode の値が範囲外: {contract['package_mode']!r}（bundle として全 check を流した）",
            suggested_fix=f"package_mode を {' / '.join(PACKAGE_MODES)} のどれかにする"))
    scoped = contract.get("skill_dependencies")
    if scoped is not None:
        entry_points = contract.get("entry_points", {})
        declared_skills = set(
            _str_list(entry_points.get("skills")) if isinstance(entry_points, dict) else []
        )
        allowed_dependencies = set(_str_list(contract.get("depends_on")))

        def scoped_finding(evidence: str) -> None:
            findings.append(make_finding(
                "PKG-002", len(findings) + 1,
                f"{plugin_dir}/references/package-contract.json#skill_dependencies",
                evidence,
                suggested_fix=(
                    "skill_dependencies を entry_points.skills のキーと "
                    "depends_on の部分集合だけで構成する"
                ),
            ))

        if not isinstance(scoped, dict):
            scoped_finding("skill_dependencies は object でなければならない")
        else:
            for skill, dependencies in scoped.items():
                if skill not in declared_skills:
                    scoped_finding(
                        f"skill_dependencies のキーが entry_points.skills 未宣言: {skill}"
                    )
                if not isinstance(dependencies, list) or not all(
                    isinstance(item, str) and item for item in dependencies
                ):
                    scoped_finding(
                        f"skill_dependencies.{skill} は plugin slug 配列でなければならない"
                    )
                    continue
                if len(dependencies) != len(set(dependencies)):
                    scoped_finding(f"skill_dependencies.{skill} に重複がある")
                undeclared = sorted(set(dependencies) - allowed_dependencies)
                if undeclared:
                    scoped_finding(
                        f"skill_dependencies.{skill} が depends_on 外を参照: {undeclared}"
                    )
    return findings


# byte-compile の生成物は配布物ではない。.pyc には元ファイルの絶対パスと mtime が埋まるので、
# 正本とコピーで別々に生成されると中身が同じでも fingerprint がずれ、PKG-003 の偽陽性になる。
# pytest が起動したディレクトリに置く .pytest_cache と、macOS の Finder が置く .DS_Store も同じ理由で除く。
# 除外と算出は plugins/harness-creator/scripts/feedback_contract_ssot.py の directory_content_sha256 と
# 同じにする (配布物では SSOT を import できる位置に無いので写す。一致は test で固定している)。
_BYTECODE_CACHE_DIR = "__pycache__"
_BYTECODE_SUFFIXES = (".pyc", ".pyo")
_PYTEST_CACHE_DIR = ".pytest_cache"
_FINDER_METADATA = ".DS_Store"


def _is_local_artifact(relative: Path) -> bool:
    """fingerprint に含めない、手元で生成されるファイル (bytecode cache・pytest cache・.DS_Store)。"""
    return (
        _BYTECODE_CACHE_DIR in relative.parts
        or relative.suffix in _BYTECODE_SUFFIXES
        or _PYTEST_CACHE_DIR in relative.parts
        or relative.name == _FINDER_METADATA
    )


def _tree_fingerprint(root: Path) -> str:
    """Directory 内容を path・種類 (file/dir/symlink) 込みで hash し、物理 vendored copy の同一性を判定する。

    symlink は辿らず link 先の文字列を hash する。bytecode cache・.pytest_cache・.DS_Store を
    除いた後に、子孫にファイル・symlink・その他の非ディレクトリ項目があるディレクトリを数える。
    読めないファイルや symlink は OSError を上げる (main で exit 2)。
    """
    entries: list[tuple[Path, bytes]] = []
    populated_dirs: set[Path] = set()
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if _is_local_artifact(relative):
            continue
        if path.is_symlink():
            kind = b"L"
        elif path.is_file():
            kind = b"F"
        elif path.is_dir():
            kind = b"D"
        else:
            kind = b"O"
        if kind != b"D":
            populated_dirs.update(relative.parents)
        entries.append((relative, kind))

    digest = hashlib.sha256()
    for relative, kind in sorted(entries, key=lambda entry: entry[0].as_posix()):
        if kind == b"D" and relative not in populated_dirs:
            continue
        payload = b""
        if kind == b"L":
            payload = os.readlink(root / relative).encode("utf-8")
        elif kind == b"F":
            payload = (root / relative).read_bytes()
        digest.update(kind + b"\0" + relative.as_posix().encode("utf-8") + b"\0" + payload + b"\0")
    return digest.hexdigest()


def check_pkg_003(plugin_dir: Path) -> list[dict]:
    findings: list[dict] = []
    target_name = plugin_dir.name
    plugins_root = plugin_dir.parent
    skill_names: dict[str, list[str]] = {}
    skill_fingerprints: dict[str, list[str]] = {}
    agent_names: dict[str, list[str]] = {}
    for plug in plugins_root.iterdir():
        if not plug.is_dir() or not (plug / ".claude-plugin").exists():
            continue
        # 名前空間の「所有」は実体 (非 symlink) のみ。symlink は他 plugin の単一スキルを
        # 共有配備したもの (例: run-skill-feedback を全 plugin へ配備) であり、同一スキルの
        # 参照に過ぎず真の名前衝突ではない。所有者カウントから除外する (PKG-003 偽陽性防止)。
        for sk in (plug / "skills").glob("*/SKILL.md") if (plug / "skills").exists() else []:
            if sk.parent.is_symlink():
                continue
            name = sk.parent.name
            skill_names.setdefault(name, []).append(plug.name)
            if name == "run-skill-feedback":  # 一致を見るのは配布コピーだけ
                skill_fingerprints.setdefault(name, []).append(_tree_fingerprint(sk.parent))
        for ag in (plug / "agents").glob("*.md") if (plug / "agents").exists() else []:
            if ag.is_symlink():
                continue
            agent_names.setdefault(ag.stem, []).append(plug.name)
    idx = 1
    for name, owners in skill_names.items():
        shared_feedback_copy = (
            name == "run-skill-feedback"
            and len(skill_fingerprints.get(name, [])) == len(owners)
            and len(set(skill_fingerprints[name])) == 1
        )
        if len(owners) > 1 and target_name in owners and not shared_feedback_copy:
            findings.append(make_finding(
                "PKG-003", idx,
                f"plugins/{','.join(owners)}/skills/{name}",
                f"skill 名 {name} が複数 plugin で衝突: {owners}",
                suggested_fix="kebab-case 名を一意化、または domain prefix で名前空間分離"))
            idx += 1
    for name, owners in agent_names.items():
        if len(owners) > 1 and target_name in owners:
            findings.append(make_finding(
                "PKG-003", idx,
                f"plugins/{','.join(owners)}/agents/{name}.md",
                f"agent 名 {name} が複数 plugin で衝突: {owners}",
                suggested_fix="agent 名を一意化"))
            idx += 1
    return findings


def check_pkg_004(plugin_dir: Path) -> list[dict]:
    findings: list[dict] = []
    skills_dir = plugin_dir / "skills"
    if not skills_dir.exists():
        return findings
    idx = 1
    for sk_md in skills_dir.glob("*/SKILL.md"):
        # Symlinked compatibility skills are owned and validated by their
        # source plugin; they are not repackaged by the target plugin.
        if sk_md.parent.is_symlink():
            continue
        fm = parse_frontmatter(sk_md.read_text(encoding="utf-8"))
        if fm is None:
            findings.append(make_finding(
                "PKG-004", idx, str(sk_md),
                "frontmatter が解析できない（--- で囲まれていない）",
                suggested_fix="03章フォーマットで frontmatter を追加"))
            idx += 1
            continue
        for key in sorted(SKILL_FRONTMATTER_REQUIRED):
            if _unquote(fm.get(key)):
                continue
            findings.append(make_finding(
                "PKG-004", idx, str(sk_md),
                f"必須キー欠落: {key}（空値も欠落扱い）",
                suggested_fix=f"{key} を追加"))
            idx += 1
        exemptions = _parse_completeness_exemptions(fm)
        for key in sorted(SKILL_FRONTMATTER_RECOMMENDED):
            category = COMPLETENESS_CATEGORIES[key]
            if exemptions.get(category):
                continue
            values = _as_list(fm.get(key))
            if values:
                continue
            findings.append(make_finding(
                "PKG-004", idx, str(sk_md),
                f"推奨キー欠落または空値: {key}（理由付き completeness_exempt: {category} で代替可）",
                severity="P1",
                suggested_fix=(
                    "workflow-manifest.json の実体参照を追加、または理由付き manifest exemption を宣言"
                    if key == "manifest" else f"非空の {key} を追加"
                )))
            idx += 1
    return findings


def _agent_ref_name(ref: str) -> str:
    """subagent_refs の 1 件を agent 名にする (`agents/x.md` と書いた参照も x として扱う)。"""
    return Path(ref).stem if ref.endswith(".md") else ref


def check_pkg_005(plugin_dir: Path) -> list[dict]:
    """agents/*.md の frontmatter name と SKILL.md の subagent_refs を突き合わせる。

    見るのは 2 方向: (1) 各 agent ファイルの name が無いか、ファイル名 (拡張子を除く) と違う、
    (2) subagent_refs (block list でも flow list `[a, b]` でもよい) が指す agent が無い。
    """
    findings: list[dict] = []
    agents_dir = plugin_dir / "agents"
    skills_dir = plugin_dir / "skills"
    idx = 1
    actual_agents: set[str] = set()
    for agent_md in sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []:
        actual_agents.add(agent_md.stem)
        fm = parse_frontmatter(agent_md.read_text(encoding="utf-8"))
        declared_name = _unquote(fm.get("name")) if fm else ""
        if declared_name != agent_md.stem:
            findings.append(make_finding(
                "PKG-005", idx, str(agent_md),
                f"agent の frontmatter name ({declared_name or '<なし>'}) がファイル名 {agent_md.stem} と一致しない",
                suggested_fix=f"frontmatter に name: {agent_md.stem} を書くか、ファイル名を name に合わせる"))
            idx += 1
    declared_agents: set[str] = set()
    for sk_md in skills_dir.glob("*/SKILL.md") if skills_dir.is_dir() else []:
        if sk_md.parent.is_symlink():
            continue
        fm = parse_frontmatter(sk_md.read_text(encoding="utf-8"))
        if fm and "subagent_refs" in fm:
            declared_agents.update(_agent_ref_name(ref) for ref in _as_list(fm["subagent_refs"]))
    for missing in sorted(declared_agents - actual_agents):
        findings.append(make_finding(
            "PKG-005", idx,
            f"{plugin_dir}/agents/{missing}.md",
            f"SKILL.md で subagent_refs 宣言があるが agent ファイルが存在しない: {missing}",
            suggested_fix=f"agents/{missing}.md を作成、または SKILL.md の subagent_refs から削除"))
        idx += 1
    return findings


# BEGIN hook-retirement parser
from datetime import timedelta

RETIREMENT_ZONE = timezone(timedelta(hours=14))
SCRIPT_PATH = re.compile(r"(?:[\w.-]+/)*[\w.-]+\.(?:py|sh)", re.ASCII)
MARKER = re.compile(r"# retired-hook: since=(\d{4}-\d{2}-\d{2}) replaced_by=(\S+)")
PYTHON_DRAIN = """import sys

if __name__ == "__main__":
    sys.stdin.buffer.read()
"""
PYTHON_FORWARD = """import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    target = (Path(__file__).resolve().parent / {relative}).resolve()
    argv = [sys.executable, "-I", str(target), *sys.argv[1:]]
    if sys.platform == "win32":
        raise SystemExit(subprocess.run(argv, check=False).returncode)
    os.execv(sys.executable, argv)
"""
SHELL_DRAIN = "cat >/dev/null\nexit 0\n"
SHELL_FORWARD = 'exec "$(dirname -- "$0")"/{relative} "$@"\n'


def retirement_date(now: datetime) -> date:
    """UTC+14 の日付を上限にして、どの地域の当日も受け付ける。"""
    return now.astimezone(RETIREMENT_ZONE).date()


def valid_script(path: str) -> bool:
    return SCRIPT_PATH.fullmatch(path) is not None and not {".", ".."}.intersection(path.split("/"))


def parse_tombstone(path: str, source: str, today: date) -> tuple[date, str]:
    """リポジトリ相対パスを受け取り、退役日・転送先の形式・本体を照合する。"""
    parts = path.split("/", 2)
    if len(parts) != 3 or parts[0] != "plugins" or not valid_script(parts[2]):
        raise ValueError("退役ファイルにはプラグイン内の .py または .sh のパスが必要です")
    local = parts[2]
    if source.startswith("\ufeff"):
        raise ValueError("退役ファイルの先頭の UTF-8 BOM を外してください")
    shell = local.endswith(".sh")
    shebang = "#!/bin/sh\n" if shell else "#!/usr/bin/env python3\n"
    content = source.removeprefix(shebang)
    if shell and content == source:
        raise ValueError("退役するシェルスクリプトに #!/bin/sh がありません")
    header, _, body = content.partition("\n")
    match = MARKER.fullmatch(header)
    if not match:
        raise ValueError("冒頭に '# retired-hook: since=YYYY-MM-DD replaced_by=<相対パス|none>' が必要です")
    since = date.fromisoformat(match[1])
    if since > today:
        raise ValueError("退役日が検査日より後です")
    target = match[2]
    if target == "none":
        expected = SHELL_DRAIN if shell else PYTHON_DRAIN
    else:
        suffix = ".sh" if shell else ".py"
        if not valid_script(target) or target == local or not target.endswith(suffix):
            raise ValueError("replaced_by は同じプラグインの同じ種類のスクリプトを指してください")
        relative = posixpath.relpath(target, posixpath.dirname(local))
        expected = (
            SHELL_FORWARD.format(relative=shlex.quote(relative))
            if shell else PYTHON_FORWARD.format(relative=json.dumps(relative))
        )
    if body != expected:
        raise ValueError("退役ファイルの処理が退役契約の雛形と一致しません")
    return since, target


def is_retired_hook(path: Path, plugin_dir: Path, *, today: date | None = None) -> bool:
    """正規の退役ファイルだけを現役フックの列挙から外す。"""
    try:
        if path.suffix not in {".py", ".sh"} or path.is_symlink():
            return False
        local = path.relative_to(plugin_dir).as_posix()
        source = path.read_bytes().decode("utf-8")
        parse_tombstone(f"plugins/{plugin_dir.name}/{local}", source, today or retirement_date(datetime.now(timezone.utc)))
    except (OSError, ValueError):
        return False
    return True
# END hook-retirement parser


def check_pkg_006(plugin_dir: Path) -> list[dict]:
    """hook の登録と実体を両方向で突き合わせる。解決したパスは拡張子まで含めて比べる。

    登録元: hooks/hooks.json (plugin.json に hooks キーが無くても Claude Code が読む既定の場所)・
    plugin.json の hooks (object ならその中身、文字列か文字列の配列なら指す hooks file)・package
    contract と plugin.json の entry_points.hooks・settings/*.json の hooks。
    (1) hooks/ 直下の現役 *.py / *.sh が、どの登録元にも登録されていない。
    (2) 登録だけあって実体が無い。command は `${CLAUDE_PLUGIN_ROOT}/hooks/...` のように plugin root
    から hooks/ を指す token だけを見る (`~/.claude/hooks/` や `.git/hooks/` は plugin の外なので見ない)。
    CLI と hook で 1 本の script を共用するときは command が plugin root から scripts/ などの実体を
    直接指す (hooks/ に symlink の別名を置くと Grok の local install は落とし、Antigravity の変換は
    拒む)。hooks/ に現役の同名ファイルが無いときは、entry_points.hooks のファイル名をそこへ解決する。
    (3) 退役規約を満たすファイルが登録されている。
    hooks file が JSON の object として読めないときも fail にする (Claude Code はその hook を読めない)。
    """
    findings: list[dict] = []
    hooks_dir = plugin_dir / "hooks"
    settings_dir = plugin_dir / "settings"
    actual_hooks = (
        {p for p in hooks_dir.glob("*") if (p.is_file() or p.is_symlink()) and p.suffix in {".py", ".sh"}}
        if hooks_dir.is_dir() else set()
    )
    # plugin 内で解決した path → (最初の登録元, 登録された文字列)
    registered: dict[Path, tuple[str, str]] = {}
    entry_point_names: list[tuple[str, str]] = []
    # hook command が hooks/ の外から直接呼ぶ script (名前 → path)
    wired_elsewhere: dict[str, Path] = {}

    def malformed(source: str) -> None:
        findings.append(make_finding(
            "PKG-006", len(findings) + 1, source,
            "hooks の構造または command が不正",
            suggested_fix="hooks を event ごとの配列と、その中の hooks 配列で構成する"))

    def inside_plugin(path: Path) -> bool:
        try:
            return path.resolve().is_relative_to(plugin_dir.resolve())
        except (OSError, RuntimeError):
            return False

    def register(source: str, value: str, target: Path) -> None:
        registered.setdefault(Path(os.path.normpath(target)), (source, value))

    def register_entry_point(source: str, value: str) -> None:
        if "/" in value:
            register(source, value, plugin_dir / value)
            return
        target = hooks_dir / value
        if value in wired_elsewhere and (
            not target.exists()
            or (inside_plugin(target) and target.is_file() and is_retired_hook(target, plugin_dir))
        ):
            target = wired_elsewhere[value]
        register(source, value, target)

    def register_hook_commands(source: str, hooks: object, location: Path) -> None:
        """Claude/Codex hook map に含まれる command entrypoint を登録する。"""
        if not isinstance(hooks, dict):
            malformed(str(location))
            return
        for event_hooks in hooks.values():
            if not isinstance(event_hooks, list):
                malformed(str(location))
                continue
            for entry in event_hooks if isinstance(event_hooks, list) else []:
                if not isinstance(entry, dict):
                    malformed(str(location))
                    continue
                # settings の旧形式 {command: ...} も受理する。
                inner = entry.get("hooks", [entry] if "command" in entry else [])
                if not isinstance(inner, list):
                    malformed(str(location))
                    continue
                for hook in inner if isinstance(inner, list) else []:
                    if not isinstance(hook, dict):
                        malformed(str(location))
                        continue
                    command = hook.get("command") if isinstance(hook, dict) else None
                    if "command" in hook and not isinstance(command, str):
                        malformed(str(location))
                        continue
                    if not isinstance(command, str) or not command:
                        continue
                    try:
                        tokens = shlex.split(command)
                    except ValueError:
                        malformed(str(location))
                        continue
                    for token in tokens:
                        wired = _WIRED_HOOK_SCRIPT.search(token)
                        if wired and not wired.group("path").startswith("hooks/"):
                            target = plugin_dir / wired.group("path")
                            wired_elsewhere[target.name] = target
                            register(source, token, target)
                            continue
                        if "/hooks/" not in token:
                            continue
                        prefix, rest = token.split("/hooks/", 1)
                        if rest and prefix in {
                            "", ".", "${CLAUDE_PLUGIN_ROOT}", "$CLAUDE_PLUGIN_ROOT",
                            "${PLUGIN_ROOT}", "$PLUGIN_ROOT", "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}",
                        }:
                            register(source, token, hooks_dir / rest)

    read_hook_files: set[Path] = set()

    def register_hook_file(label: str, hook_file: Path) -> None:
        """hooks file 1 つの command を登録する。同じ file を 2 回読まない。"""
        try:
            resolved = hook_file.resolve()
        except (OSError, RuntimeError):
            findings.append(make_finding(
                "PKG-006", len(findings) + 1, str(hook_file),
                f"hooks file の実体を解決できない: {label}"))
            return
        if resolved in read_hook_files:
            return
        read_hook_files.add(resolved)
        if not inside_plugin(resolved):
            findings.append(make_finding(
                "PKG-006", len(findings) + 1, str(hook_file),
                f"hooks file の実体が plugin の中に無い: {label}"))
            return
        try:
            hook_data = _load_json_object(hook_file)
        except (OSError, UnicodeError):
            hook_data = None
        if hook_data is None:
            findings.append(make_finding(
                "PKG-006", len(findings) + 1, str(hook_file),
                f"hooks file を JSON の object として読めない: {label}",
                suggested_fix="hooks file を {\"hooks\": {<event>: [...]}} の JSON object に直す"))
            return
        register_hook_commands(label, hook_data.get("hooks", {}), hook_file)

    # plugin.json に hooks キーが無くても、Claude Code は hooks/hooks.json を読む
    default_hook_file = hooks_dir / "hooks.json"
    if default_hook_file.is_file() or default_hook_file.is_symlink():
        register_hook_file("hooks/hooks.json", default_hook_file)

    plugin_json = plugin_dir / ".claude-plugin" / "plugin.json"
    if plugin_json.exists():
        data = _load_json_object(plugin_json) or {}
        hooks = data.get("hooks", {})
        if isinstance(hooks, dict):
            register_hook_commands("plugin.json hooks", hooks, plugin_json)
        elif not isinstance(hooks, str) and not (
            isinstance(hooks, list) and all(isinstance(item, str) for item in hooks)
        ):
            malformed(str(plugin_json))
        for hook_ref in [hooks] if isinstance(hooks, str) else _str_list(hooks):
            hook_file = plugin_dir / hook_ref
            if inside_plugin(hook_file) and hook_file.is_file():
                register_hook_file(hook_ref, hook_file)
            else:
                findings.append(make_finding(
                    "PKG-006", len(findings) + 1, str(plugin_json),
                    f"plugin.json の hooks が指す file が plugin の中に無い: {hook_ref}",
                    suggested_fix="hooks に plugin root からの相対 path で実在する hooks file を書く"))
        entry_points = data.get("entry_points", {})
        if isinstance(entry_points, dict):
            for hook_name in _str_list(entry_points.get("hooks")):
                entry_point_names.append(("plugin.json entry_points.hooks", hook_name))

    # Harness-only entrypoint 台帳の正本は package-contract sidecar。
    # 公式 Claude plugin manifest に entry_points を混在させない。
    contract = load_package_contract(plugin_dir)
    if isinstance(contract, dict):
        entry_points = contract.get("entry_points", {})
        if isinstance(entry_points, dict):
            for hook_name in _str_list(entry_points.get("hooks")):
                entry_point_names.append(("package-contract entry_points.hooks", hook_name))
    if settings_dir.is_dir():
        for cfg in sorted(settings_dir.glob("*.json")):
            data = _load_json_object(cfg)
            if data is None:
                continue
            hooks = data.get("hooks", {})
            # 旧 settings 形式の basename command だけを追加登録する。
            if isinstance(hooks, dict):
                for event_hooks in hooks.values():
                    for h in event_hooks if isinstance(event_hooks, list) else []:
                        cmd = h.get("command") if isinstance(h, dict) else None
                        if (isinstance(cmd, str) and "/" not in cmd and len(cmd.split()) == 1
                                and hooks_dir / cmd in actual_hooks):
                            register(f"settings/{cfg.name}", cmd, hooks_dir / cmd)
            register_hook_commands(f"settings/{cfg.name}", hooks, cfg)
    for source, value in entry_point_names:
        register_entry_point(source, value)

    for hook in sorted(actual_hooks | registered.keys()):
        registration = registered.get(hook)
        source, value = registration or ("hooks/", hook.name)
        idx = len(findings) + 1
        if not inside_plugin(hook) or not hook.is_file():
            findings.append(make_finding(
                "PKG-006", idx, str(hook),
                f"{source} に登録された hook の実体が plugin の中に無い: {value}",
                suggested_fix="登録を実在する hooks/ のファイルに直すか、登録を外す"))
        elif is_retired_hook(hook, plugin_dir):
            if registration:
                findings.append(make_finding(
                    "PKG-006", idx, str(hook),
                    f"{source} が退役済み hook を登録している: {value}",
                    suggested_fix="現行の hook 設定・契約から退役ファイルの登録を外す"))
        elif not registration and not is_import_only_support_module(hook):
            findings.append(make_finding(
                "PKG-006", idx, str(hook),
                "hook ファイル実体は存在するが plugin hook 契約に未登録",
                suggested_fix=f"hooks/hooks.json または package contract に {hook.name} を追加"))
    return findings


def _pkg007_script_refs(skill_md: Path) -> tuple[list[str], str | None]:
    """YAML 宣言を検証する。注釈は YAML comment としてのみ受理する。"""
    try:
        import yaml
    except ImportError as exc:
        raise ValueError("PKG-007 requires PyYAML>=6.0 (uv run または依存を事前install)") from exc

    class UniqueSafeLoader(yaml.SafeLoader):
        pass

    def unique_mapping(loader, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            try:
                duplicate = key in result
            except TypeError as exc:
                raise yaml.constructor.ConstructorError(None, None, "invalid mapping key", key_node.start_mark) from exc
            if duplicate:
                raise yaml.constructor.ConstructorError(None, None, f"duplicate YAML key: {key!r}", key_node.start_mark)
            result[key] = loader.construct_object(value_node, deep=deep)
        return result

    UniqueSafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)
    text = skill_md.read_text(encoding="utf-8")
    block = _frontmatter_block(text)
    if block is None:
        return [], "frontmatter が無い、または閉じられていない"
    try:
        fm = yaml.load(block, Loader=UniqueSafeLoader)
    except yaml.YAMLError as exc:
        return [], f"frontmatter YAML が不正: {exc}"
    if not isinstance(fm, dict):
        return [], "frontmatter は mapping でなければならない"
    if "script_refs" not in fm:
        return [], None
    refs = fm["script_refs"]
    if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
        return [], "script_refs は非空文字列の配列でなければならない（空配列は可）"
    return refs, None


def check_pkg_007(plugin_dir: Path) -> list[dict]:
    """明示 script_refs と従来の root scripts 検査の和集合。"""
    findings: list[dict] = []
    root = plugin_dir.resolve()
    # 実体ごとに集約する。missing は宣言元 SKILL.md に finding を置く。
    candidates: dict[str, dict] = {}

    def add_candidate(path: Path, source: Path | None, ref: str) -> None:
        errors: list[str] = []
        try:
            real = path.resolve(strict=True)
        except (FileNotFoundError, NotADirectoryError, RuntimeError) as exc:
            real = path.absolute()
            errors.append(f"実体が無い、または解決不能: {ref} ({type(exc).__name__})")
        key = str(real)
        item = candidates.setdefault(key, {
            "path": path, "real": real, "sources": [], "errors": [], "explicit": False,
        })
        item["errors"].extend(errors)
        if source is not None:
            item["explicit"] = True
            item["sources"].append(f"{source}: {ref}")
            if errors:
                item["missing_source"] = source

    for skill_md in sorted((plugin_dir / "skills").glob("*/SKILL.md")):
        try:
            skill_real = skill_md.resolve(strict=True)
        except (FileNotFoundError, NotADirectoryError, RuntimeError) as exc:
            refs, error = [], f"SKILL.md の実体を解決できない: {exc}"
        else:
            if not skill_real.is_relative_to(root):
                refs, error = [], "plugin の外を指す SKILL.md"
            else:
                # 読取不能・非UTF-8・依存不足は main が exit 2 にする。
                refs, error = _pkg007_script_refs(skill_md)
        if error:
            findings.append(make_finding("PKG-007", len(findings) + 1, str(skill_md), error))
            continue
        for ref in refs:
            choices = [skill_md.parent / ref, plugin_dir / ref]
            # lexists の最初を採用する。broken/external 第一候補から後方救済しない。
            selected = next((path for path in choices if os.path.lexists(path)), choices[0])
            add_candidate(selected, skill_md, ref)

    scripts_dir = plugin_dir / "scripts"
    if scripts_dir.is_dir():
        for path in sorted(scripts_dir.glob("*")):
            if path.suffix in {".py", ".sh"} and (path.is_file() or path.is_symlink()):
                add_candidate(path, None, str(path))

    for key in sorted(candidates):
        item = candidates[key]
        path, real = item["path"], item["real"]
        errors = item["errors"]
        if not errors:
            if not real.is_relative_to(root):
                errors.append("script の実体が plugin の中に無い（PKG-009 の例外宣言では免除しない）")
            elif not real.is_file():
                errors.append("script の実体が通常ファイルでない")
            elif not item["explicit"] and is_import_only_support_module(real):
                continue
            else:
                with real.open("rb") as stream:
                    has_shebang = stream.read(2) == b"#!"
                if not has_shebang:
                    errors.append("shebang 欠落")
                if not real.stat().st_mode & 0o111:
                    errors.append("実行可能ビットなし (+x)")
        if errors:
            evidence = "; ".join(dict.fromkeys(errors))
            if item["sources"]:
                evidence += " / 参照元: " + "; ".join(dict.fromkeys(item["sources"]))
            location = str(item.get("missing_source", real))
            fixable = errors == ["実行可能ビットなし (+x)"]
            findings.append(make_finding(
                "PKG-007", len(findings) + 1, location, evidence,
                suggested_fix=f"chmod +x {real}" if fixable else "",
                auto_fixable=fixable))
    return findings


def check_pkg_008(plugin_dir: Path) -> list[dict]:
    findings: list[dict] = []
    settings_dir = plugin_dir / "settings"
    if not settings_dir.exists():
        return findings
    idx = 1
    for cfg in settings_dir.glob("*.json"):
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            findings.append(make_finding(
                "PKG-008", idx, str(cfg),
                f"JSON 解析エラー: {exc}",
                suggested_fix="JSON 構文を修正"))
            idx += 1
            continue
        if not isinstance(data, dict):
            findings.append(make_finding(
                "PKG-008", idx, str(cfg),
                f"JSON の最上位が object でない ({type(data).__name__})",
                suggested_fix="settings の JSON を object にする"))
            idx += 1
            continue
        if "$schema" not in data:
            findings.append(make_finding(
                "PKG-008", idx, str(cfg),
                "$schema フィールド欠落 (34a INV-2 違反)",
                severity="P1", suggested_fix="$schema を追加"))
            idx += 1
    return findings


def check_pkg_014(plugin_dir: Path) -> list[dict]:
    """Validate declared skill kind/combinators against runtime wiring.

    PKG-014 is intentionally not another presence check. It proves that each
    declared combinator has the configuration/body structure that implements
    its runtime behavior, and that kind-specific runtime claims do not drift.
    """
    findings: list[dict] = []
    skills_dir = plugin_dir / "skills"
    if not skills_dir.exists():
        return findings
    idx = 1

    def add(location: Path, evidence: str, suggested_fix: str) -> None:
        nonlocal idx
        findings.append(make_finding(
            "PKG-014", idx, str(location), evidence, severity="P1",
            suggested_fix=suggested_fix,
        ))
        idx += 1

    for sk_md in sorted(skills_dir.glob("*/SKILL.md")):
        if sk_md.parent.is_symlink():
            continue
        text = sk_md.read_text(encoding="utf-8")
        fm = parse_frontmatter(text)
        frontmatter = _frontmatter_block(text)
        if fm is None or frontmatter is None:
            add(sk_md, "frontmatter を解析できず runtime contract を確定できない",
                "正規の SKILL.md frontmatter を追加")
            continue

        kind = _unquote(fm.get("kind"))
        if kind not in SKILL_KINDS:
            add(sk_md, f"未対応 kind または空値: {kind or '<empty>'}",
                f"kind を {sorted(SKILL_KINDS)} のいずれかに修正")
            continue
        combinators = set(_as_list(fm.get("combinators")))
        unknown = combinators - KNOWN_COMBINATORS
        for combinator in sorted(unknown):
            add(sk_md, f"未定義 combinator: {combinator}",
                "run-build-skill が定義する combinator 名へ修正")

        goal_block = _nested_mapping_block(frontmatter, "goal_seek")
        feedback_block = _nested_mapping_block(frontmatter, "feedback_contract")
        feedback_exempt = (
            feedback_block is not None
            and bool(_mapping_scalar(feedback_block, "skip_reason"))
        )
        if goal_block is not None and "with-goal-seek" not in combinators:
            add(sk_md, "goal_seek runtime 宣言があるが with-goal-seek combinator が未宣言",
                "combinators に with-goal-seek を追加")
        if (
            feedback_block is not None
            and not feedback_exempt
            and "with-feedback-contract" not in combinators
        ):
            add(sk_md, "feedback_contract runtime 宣言があるが with-feedback-contract combinator が未宣言",
                "combinators に with-feedback-contract を追加")

        if "with-goal-seek" in combinators:
            if kind not in LOOP_KINDS:
                add(sk_md, f"with-goal-seek は loop kind 専用だが kind={kind}",
                    f"kind を {sorted(LOOP_KINDS)} のいずれかにするか combinator を外す")
            if goal_block is None:
                add(sk_md, "with-goal-seek 宣言に対する goal_seek mapping がない",
                    "goal_seek.engine/max_loops/fork を追加")
            else:
                engine = _mapping_scalar(goal_block, "engine")
                fork = _mapping_scalar(goal_block, "fork")
                max_loops = _mapping_scalar(goal_block, "max_loops")
                if engine not in {"inline", "run-goal-seek", "task-graph"}:
                    add(sk_md, f"goal_seek.engine が未対応または空: {engine or '<empty>'}",
                        "新規の宣言は engine を inline または task-graph に修正")
                if fork not in {"inline", "subagent", "agent-team"}:
                    add(sk_md, f"goal_seek.fork が未対応または空: {fork or '<empty>'}",
                        "fork を inline/subagent/agent-team のいずれかに修正")
                if not max_loops.isdigit() or int(max_loops) < 1:
                    add(sk_md, f"goal_seek.max_loops が 1 以上の整数でない: {max_loops or '<empty>'}",
                        "max_loops を 1 以上の整数に修正")
            if not re.search(r"^##\s+ゴールシーク実行\s*$", text, re.MULTILINE):
                add(sk_md, "with-goal-seek 宣言に対する本文のゴールシーク実行配線がない",
                    "## ゴールシーク実行 に実行ループと停止条件を追加")

        if "with-feedback-contract" in combinators and not feedback_exempt:
            if feedback_block is None:
                add(sk_md, "with-feedback-contract 宣言に対する feedback_contract mapping がない",
                    "feedback_contract.max_iterations/criteria を追加")
            else:
                max_iterations = _mapping_scalar(feedback_block, "max_iterations")
                if not max_iterations.isdigit() or int(max_iterations) < 1:
                    add(sk_md, f"feedback_contract.max_iterations が 1 以上の整数でない: {max_iterations or '<empty>'}",
                        "max_iterations を 1 以上の整数に修正")
                for scope in ("inner", "outer"):
                    if not re.search(rf"^\s+loop_scope:\s*{scope}\s*(?:#.*)?$", feedback_block, re.MULTILINE):
                        add(sk_md, f"feedback_contract.criteria に loop_scope={scope} がない",
                            f"criteria に {scope} の受入基準を 1 件以上追加")

        if "with-knowledge" in combinators and not (sk_md.parent / "knowledge").is_dir():
            add(sk_md, "with-knowledge 宣言に対する knowledge/ 実体がない",
                "knowledge/ とその schema/index を同梱")
        if "with-hooks" in combinators and not (plugin_dir / "hooks").is_dir():
            add(sk_md, "with-hooks 宣言に対する plugin hooks/ 実体がない",
                "hooks/ 実体を追加するか combinator 宣言を外す")
    return findings


CHECK_FUNCTIONS = {
    "PKG-002": check_pkg_002,
    "PKG-003": check_pkg_003,
    "PKG-004": check_pkg_004,
    "PKG-005": check_pkg_005,
    "PKG-006": check_pkg_006,
    "PKG-007": check_pkg_007,
    "PKG-008": check_pkg_008,
    "PKG-014": check_pkg_014,
}

NA_FOR_SKILL_ONLY = {"PKG-003", "PKG-005", "PKG-006", "PKG-007", "PKG-008", "PKG-014"}


def run_checks(plugin_dir: Path, pkg_ids: list[str]) -> dict:
    package_mode = get_package_mode(plugin_dir)
    result_checks: dict[str, dict] = {}
    for pkg_id in pkg_ids:
        if package_mode == "skill-only" and pkg_id in NA_FOR_SKILL_ONLY:
            result_checks[pkg_id] = {
                "status": "not_applicable",
                "findings": [],
                "last_run_at": now_iso(),
                "skip_reason": f"package_mode=skill-only では {pkg_id} は適用対象外",
            }
            continue
        findings = CHECK_FUNCTIONS[pkg_id](plugin_dir)
        result_checks[pkg_id] = {
            "status": "fail" if findings else "pass",
            "findings": findings,
            "last_run_at": now_iso(),
        }
    counts = {"pass": 0, "fail": 0, "skip": 0, "not_applicable": 0}
    for v in result_checks.values():
        counts[v["status"]] += 1
    return {
        # last_run_at と同じ UTC の日付にする (ローカル日付だと日付の境目でずれる)
        "run_id": f"pkg-validate-{plugin_dir.name}-{datetime.now(timezone.utc).strftime('%Y%m%d')}-001",
        "target_plugin": plugin_dir.name,
        "package_mode": package_mode,
        "pkg_checks": result_checks,
        "verdict": {"total": len(pkg_ids), **counts},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", default="all",
                    help="pkg-002〜pkg-008 / pkg-014 のカンマ区切り、または all")
    ap.add_argument("--plugin", help="plugin 名（互換: --plugins-root/<name> で解決）")
    ap.add_argument("--plugin-dir", help="検査対象 plugin ディレクトリ。marketplace 単独 install ではこちらを優先")
    ap.add_argument("--plugins-root", help="兄弟 plugin を含む root。未指定時は $CLAUDE_PLUGIN_ROOT の親または dev fallback")
    ap.add_argument("--output", default="-")
    args = ap.parse_args()

    if args.plugin is not None and not re.fullmatch(r"[a-z][a-z0-9-]*[a-z0-9]", args.plugin):
        print(f"error: invalid --plugin slug: {args.plugin!r}", file=sys.stderr)
        return 2

    plugin_dir = _resolve_plugin_dir(args.plugin, args.plugin_dir, args.plugins_root)
    if plugin_dir is None:
        print("error: --plugin-dir, --plugin, or CLAUDE_PLUGIN_ROOT is required", file=sys.stderr)
        return 2
    if not plugin_dir.is_dir():
        print(f"error: plugin not found (ディレクトリでない): {plugin_dir}", file=sys.stderr)
        return 2

    if args.check == "all":
        pkg_ids = PKG_IDS
    else:
        pkg_ids = []
        for check in args.check.split(","):
            pid = check.strip().upper()
            if not pid.startswith("PKG-"):
                pid = "PKG-" + pid.split("-")[-1]
            if pid not in PKG_IDS:
                print(f"error: unsupported --check value: {args.check} (supported: {PKG_IDS})", file=sys.stderr)
                return 2
            if pid not in pkg_ids:
                pkg_ids.append(pid)

    try:
        result = run_checks(plugin_dir, pkg_ids)
        output = json.dumps(result, ensure_ascii=False, indent=2)
        if args.output == "-":
            print(output)
        else:
            Path(args.output).parent.mkdir(parents=True, exist_ok=True)
            Path(args.output).write_text(output, encoding="utf-8")
    except (OSError, ValueError, RecursionError) as exc:
        # 読めないファイル・非 UTF-8 の SKILL.md・書けない --output を fail (1) と混ぜない
        print(f"error: 入力を読めない、または出力を書けない: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 1 if result["verdict"]["fail"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
