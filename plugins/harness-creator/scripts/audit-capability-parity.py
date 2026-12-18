#!/usr/bin/env python3
# /// script
# name: audit-capability-parity
# purpose: Claude/Codex plugin capability parity を user-reachable surface 単位で監査する。
# inputs:
#   - argv: --repo-root PATH [--plugin SLUG ...|--all] [--json（互換用。出力は常に JSON）]
# outputs:
#   - stdout: plugin別のsurface inventory・violations・PASS/FAIL/ERROR と集計（error_count を含む）
#   - exit: 0=全PASS / 1=parity FAIL（file・field の欠落と値の違反）/ 2=入力・layout不正
#           （引数・repo-root・marketplace の不正は report を出さずに終了。plugin の JSON が読めない、
#           または field の JSON 型が違う plugin は verdict ERROR として記録し、残りの plugin を続ける）
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""Audit user-reachable capability parity across Claude Code and Codex plugins."""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import shlex
import sys
from datetime import date, datetime, timezone
from pathlib import Path


SHARED_MANIFEST_FIELDS = ("name", "version", "description", "author")
SURFACE_DIRS = {
    "skills": ("skills", "*/SKILL.md"),
    "agents": ("agents", "*.md"),
    "commands": ("commands", "*.md"),
    "hooks": ("hooks", "*"),
}
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".toml"}
EXECUTABLE_RE = re.compile(
    r"(?:^|[`|>\s])(?:python3?|bash|sh|node|uv\s+run)\s+|"
    r"(?:command|run|exec)\s*[:=].*CLAUDE_PLUGIN_ROOT|"
    r"CLAUDE_PLUGIN_ROOT/(?:scripts|skills|agents|hooks|lib|schemas|references)/"
)
DUAL_ROOT_RE = re.compile(
    r"\$\{PLUGIN_ROOT:-\$\{CLAUDE_PLUGIN_ROOT(?::-[^{}]+)?\}\}|"
    r"\$\{PLUGIN_ROOT:-\$CLAUDE_PLUGIN_ROOT\}"
)
LITERAL_ROOT_PLACEHOLDER_RE = re.compile(
    r"<(?:absolute-)?(?:plugin-root|skill-path)>", re.IGNORECASE
)
RUNTIME_ROOT_POLICY = "host-skill-path"
RUNTIME_ROOT_CONTRACT_TOKENS = (
    "## Runtime root contract",
    "runtime_root_policy: host-skill-path",
    "Claude Code",
    "`CLAUDE_PLUGIN_ROOT`",
    "この `SKILL.md` のabsolute path",
    "plugin manifest",
    "`cwd`",
    "literal placeholder",
    "各shell invocation",
    "`prompts/` 配下はこのowner Skill契約を継承する",
)
# 日本語の正規形 (2つ目の正規形)。英語の組と同じ役割で、どちらかの組が全部揃えば合格。
RUNTIME_ROOT_CONTRACT_TOKENS_JA = (
    "## 実行時のルートの決め方",
    "runtime_root_policy: host-skill-path",
    "Claude Code",
    "`CLAUDE_PLUGIN_ROOT`",
    "この `SKILL.md` の絶対パス",
    "プラグインの定義ファイル",
    "`cwd`",
    "置き換える前のプレースホルダ",
    "シェルを呼ぶたび",
    "`prompts/` の下のファイルも、このスキルの決まりに従う",
)
RUNTIME_ROOT_CONTRACT_TOKENS_EN = (
    "## Runtime root contract",
    "runtime_root_policy: host-skill-path",
    "Claude Code",
    "`CLAUDE_PLUGIN_ROOT`",
    "absolute `SKILL.md` path",
    "plugin manifest",
    "`cwd`",
    "literal placeholder",
    "each shell invocation",
    "`prompts/`",
)
RUNTIME_ROOT_CANONICAL_REF = (
    "../ref-cross-platform-runtime/references/runtime-portability.md"
)
RUNTIME_ROOT_CANONICAL_TOKENS = (
    "## product別 plugin root 契約",
    "${CLAUDE_PLUGIN_ROOT}",
    "absolute `SKILL.md` path",
    ".codex-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".antigravity-plugin/plugin.json",
    "cwd推測",
    "literal placeholder",
    "各shell invocation",
    "promptはowner Skill契約を継承",
)
SKILL_REF_RE = re.compile(
    r"(?<![A-Za-z0-9_-])(?:run|assign|ref|wrap|delegate)-[a-z0-9][a-z0-9-]*"
)
HOOK_PATH_RE = re.compile(
    r"/(?P<path>(?:hooks|scripts)/[A-Za-z0-9_./-]+\.(?:py|sh|js|mjs|cjs))"
)


class AuditError(RuntimeError):
    pass


class InputUnreadableError(AuditError):
    """file はあるが、JSON の object として読めない (exit 2 の入力不正に当たる)。"""


def resolve_host_skill_plugin_root(
    skill_path: str | Path, *, expected_plugin: str | None = None
) -> Path:
    """Resolve a plugin root solely from a host-supplied absolute SKILL.md path."""

    raw = Path(skill_path)
    if not raw.is_absolute() or LITERAL_ROOT_PLACEHOLDER_RE.search(str(raw)):
        raise AuditError("host skill path must be an absolute, resolved path; placeholders are invalid")
    try:
        resolved = raw.resolve(strict=True)
    except OSError as exc:
        raise AuditError(f"host skill path cannot be resolved: {raw}") from exc
    if not resolved.is_file() or resolved.name != "SKILL.md":
        raise AuditError(f"host skill path must identify SKILL.md: {resolved}")

    for ancestor in (resolved.parent, *resolved.parents):
        for relative_manifest in (
            Path(".codex-plugin/plugin.json"),
            Path(".claude-plugin/plugin.json"),
        ):
            manifest_path = ancestor / relative_manifest
            if not manifest_path.is_file():
                continue
            manifest = _load_json(manifest_path)
            manifest_name = manifest.get("name")
            if expected_plugin is not None and manifest_name != expected_plugin:
                raise AuditError(
                    f"plugin manifest name {manifest_name!r} does not match {expected_plugin!r}"
                )
            return ancestor.resolve()
    raise AuditError(f"no ancestor plugin manifest found for host skill path: {resolved}")


def _load_json(path: Path, *, required: bool = True) -> dict:
    if not path.is_file():
        if required:
            raise AuditError(f"required JSON missing: {path}")
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputUnreadableError(f"invalid JSON {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise InputUnreadableError(f"JSON root must be an object: {path}")
    return payload


def _violation(
    code: str, message: str, *, path: str | None = None, input_error: bool = False
) -> dict:
    item = {"code": code, "message": message}
    if path is not None:
        item["path"] = path
    if input_error:
        # parity の違反ではなく、入力を読めず照合できなかったことを示す。plugin の verdict は ERROR になる。
        item["input_error"] = True
    return item


def _verdict(violations: list[dict]) -> str:
    if any(item.get("input_error") for item in violations):
        return "ERROR"
    return "FAIL" if violations else "PASS"


def _marketplace_plugins(repo: Path) -> list:
    """Codex marketplace の plugins 配列。読めないか配列でなければ repo 全体の入力不正とする。"""

    path = repo / ".agents" / "plugins" / "marketplace.json"
    entries = _load_json(path).get("plugins")
    if not isinstance(entries, list):
        raise AuditError(f"marketplace plugins must be an array: {path}")
    return entries


def _marketplace_names(repo: Path) -> set[str]:
    return {
        item["name"]
        for item in _marketplace_plugins(repo)
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }


CONTRACT_FIELD_TYPES = {
    "plugin_name": str,
    "entry_points": dict,
    "depends_on": list,
    "runtime_dependencies": list,
    "codex_alternatives": dict,
}
ALTERNATIVE_FIELD_TYPES = {
    "commands": dict,
    "agents": dict,
    "hook_omissions": dict,
    "component_omissions": dict,
    "library_entry_skill": str,
}


def _contract_shape_errors(contract: dict, *, label: str) -> list[dict]:
    """field があるのに JSON 型が違う箇所を入力エラーとして返す。field が無いことは別の規則が FAIL にする。"""

    errors: list[dict] = []

    def wrong(field: str, expected: str) -> None:
        errors.append(
            _violation(
                "contract_shape_invalid",
                f"{label} {field} must be {expected}",
                input_error=True,
            )
        )

    for field, expected in CONTRACT_FIELD_TYPES.items():
        if field in contract and not isinstance(contract[field], expected):
            wrong(field, f"a JSON {expected.__name__}")
    entry_points = contract.get("entry_points")
    if isinstance(entry_points, dict):
        for kind in SURFACE_DIRS:
            names = entry_points.get(kind)
            if kind in entry_points and (
                not isinstance(names, list) or not all(isinstance(name, str) for name in names)
            ):
                wrong(f"entry_points.{kind}", "an array of strings")
    dependencies = contract.get("depends_on")
    if isinstance(dependencies, list) and not all(isinstance(item, str) for item in dependencies):
        wrong("depends_on", "an array of plugin-name strings")
    runtime_dependencies = contract.get("runtime_dependencies")
    if isinstance(runtime_dependencies, list) and not all(
        isinstance(item, dict) for item in runtime_dependencies
    ):
        wrong("runtime_dependencies", "an array of objects")
    alternatives = contract.get("codex_alternatives")
    if isinstance(alternatives, dict):
        for field, expected in ALTERNATIVE_FIELD_TYPES.items():
            if field in alternatives and not isinstance(alternatives[field], expected):
                wrong(f"codex_alternatives.{field}", f"a JSON {expected.__name__}")
    return errors


def _owner_plugin_dir(repo: Path, owner: str) -> Path | None:
    """owner は plugins/ 直下の directory 名だけを受け付ける (相対 path で repo の外を読まない)。"""

    if owner in {"", ".", ".."} or Path(owner).name != owner:
        return None
    return repo / "plugins" / owner


def _owner_declared_skills(
    repo: Path, owner: str, *, self_slug: str, violations: list[dict], code: str
) -> tuple[Path, list[str]] | None:
    """owner plugin の directory と、その契約が宣言した skills を返す。照合できなければ violation を足して None。"""

    owner_plugin = _owner_plugin_dir(repo, owner)
    if owner_plugin is None:
        violations.append(_violation(code, f"owner is not a plugin directory name: {owner!r}"))
        return None
    try:
        owner_contract = _load_json(
            owner_plugin / "references" / "package-contract.json", required=False
        )
    except AuditError as exc:
        violations.append(
            _violation(code, str(exc), input_error=isinstance(exc, InputUnreadableError))
        )
        return None
    entry_points = owner_contract.get("entry_points", {})
    declared = entry_points.get("skills", []) if isinstance(entry_points, dict) else None
    if not isinstance(declared, list) or not all(isinstance(item, str) for item in declared):
        # 自 plugin の契約の型崩れは _contract_shape_errors が先に報告している。
        if owner != self_slug:
            violations.append(
                _violation(
                    "contract_shape_invalid",
                    f"owner {owner} package contract entry_points.skills must be an array of strings",
                    input_error=True,
                )
            )
        return None
    return owner_plugin, declared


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


def _wired_hook_scripts(plugin: Path) -> set[str]:
    """hook manifest が hooks/ の外から plugin root 経由で直接呼ぶ script の名前。

    hook の入口は hooks/ 直下が基本だが、CLI と hook で 1 本の script を共用するときは
    hooks.json が scripts/ の実体を直接呼ぶ (hooks/ に symlink の別名を置くと、Grok の
    local install は落とし、Antigravity の変換は拒む)。読めない manifest は hook 照合側が報告する。
    """
    try:
        manifest = _load_json(plugin / ".claude-plugin" / "plugin.json", required=False)
        events = _hook_events(_hook_document(plugin, manifest))
    except AuditError:
        return set()
    names: set[str] = set()
    for groups in events.values():
        for group in groups:
            hooks = group.get("hooks", []) if isinstance(group, dict) else []
            for hook in hooks if isinstance(hooks, list) else []:
                command = hook.get("command") if isinstance(hook, dict) else None
                if not isinstance(command, str) or "PLUGIN_ROOT" not in command:
                    continue
                for match in HOOK_PATH_RE.finditer(command):
                    relative = match.group("path")
                    target = _contained_path(plugin, relative)
                    if (
                        not relative.startswith("hooks/")
                        and target is not None
                        and target.is_file()
                        and target.suffix in {".py", ".sh"}
                        and not is_retired_hook(plugin / relative, plugin)
                    ):
                        names.add(target.name)
    return names


def _surface_names(plugin: Path, kind: str) -> list[str]:
    directory, pattern = SURFACE_DIRS[kind]
    root = plugin / directory
    paths = sorted(root.glob(pattern)) if root.is_dir() else []
    if kind == "skills":
        return [path.parent.name for path in paths]
    if kind == "hooks":
        names = {
            path.name for path in paths
            if path.is_file() and path.suffix in {".py", ".sh"} and not is_retired_hook(path, plugin)
        }
        return sorted(names | _wired_hook_scripts(plugin))
    return [path.stem for path in paths]


def _composition_surfaces(plugin: Path, actual_hooks: list[str]) -> tuple[dict[str, list[str]], str | None]:
    """Read only public S/A/C/H refs from the stdlib-compatible composition subset."""

    path = plugin / "plugin-composition.yaml"
    empty = {kind: [] for kind in SURFACE_DIRS}
    if not path.is_file():
        return empty, "plugin-composition.yaml is required"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return empty, str(exc)
    if text.lstrip().startswith(("{", "[")):
        try:
            document = json.loads(text)
        except json.JSONDecodeError as exc:
            return empty, f"composition JSON parse error: {exc}"
        if not isinstance(document, dict):
            return empty, "composition must be an object"
        if document.get("name", document.get("plugin")) != plugin.name:
            return empty, "composition name/plugin does not match plugin directory"
        capabilities = document.get("capabilities")
        if not isinstance(capabilities, list):
            return empty, "composition capabilities must be an array"
        # JSON は YAML の有効な表現。公開面だけを既存の YAML subset に射影し、
        # 以下の同じ名前解決と双方向照合へ渡す。
        lines = [f"name: {plugin.name}", "capabilities:"]
        for capability in capabilities:
            if not isinstance(capability, dict) or not all(
                isinstance(capability.get(key), str) and capability[key]
                for key in ("kind",)
            ):
                return empty, "composition capability must have a string kind"
            ref = capability.get("ref", capability.get("path"))
            if not isinstance(ref, str) or not ref:
                return empty, "composition capability must have a string ref/path"
            lines.extend((f"  - kind: {json.dumps(capability['kind'])}",
                          f"    ref: {json.dumps(ref)}"))
        text = "\n".join(lines)
    identity = re.search(r"^(?:name|plugin):\s*([^\s#]+)", text, re.MULTILINE)
    if identity is None or identity.group(1).strip("\"'") != plugin.name:
        return empty, "composition name/plugin does not match plugin directory"
    section = None
    refs: list[tuple[str, str]] = []
    current: dict[str, str] | None = None

    def flush() -> None:
        nonlocal current
        if current and current.get("kind") and (current.get("ref") or current.get("path")):
            refs.append((current["kind"], current.get("ref") or current["path"]))
        current = None

    for raw in text.splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):", raw)
        if top:
            flush()
            section = top.group(1)
            continue
        if section != "capabilities":
            continue
        flow = re.match(r"^\s*-\s*\{(.*)\}\s*(?:#.*)?$", raw)
        if flow:
            flush()
            fields = {
                key: value.strip().strip("\"'")
                for key, value in re.findall(
                    r"([A-Za-z_][\w-]*)\s*:\s*(\"(?:[^\"\\]|\\.)*\"|'[^']*'|[^,}]+)",
                    flow.group(1),
                )
            }
            if fields.get("kind") and (fields.get("ref") or fields.get("path")):
                refs.append((fields["kind"], fields.get("ref") or fields["path"]))
            continue
        block = re.match(r"^\s*-\s+kind\s*:\s*(\S+)", raw)
        if block:
            flush()
            current = {"kind": block.group(1).strip("\"'")}
            continue
        if current is not None:
            field = re.match(r"^\s+(ref|path)\s*:\s*(.*?)\s*(?:#.*)?$", raw)
            if field:
                current[field.group(1)] = field.group(2).strip().strip("\"'")
    flush()

    surfaces = {kind: [] for kind in SURFACE_DIRS}
    hook_by_stem = {Path(name).stem: name for name in actual_hooks}
    singular = {"skill": "skills", "agent": "agents", "command": "commands", "hook": "hooks"}
    for kind, ref in refs:
        bucket = singular.get(kind)
        if bucket is None:
            continue
        if kind == "skill":
            value = Path(ref.removesuffix("/SKILL.md")).name
        elif kind in {"agent", "command"}:
            value = Path(ref).stem
        elif ref.startswith("hook:"):
            value = hook_by_stem.get(Path(ref.split("/", 1)[-1]).stem, Path(ref).name)
        else:
            value = Path(ref).name
        surfaces[bucket].append(value)
    return surfaces, None


def _resolve_component(plugin: Path, value: object) -> Path | None:
    if not isinstance(value, str) or not value.startswith("./"):
        return None
    resolved = (plugin / value).resolve()
    try:
        resolved.relative_to(plugin.resolve())
    except ValueError:
        return None
    return resolved


def _contained_path(base: Path, relative: str) -> Path | None:
    """契約に書かれた相対 path を base の中に閉じて解決する。絶対 path と外への脱出は None。"""

    if Path(relative).is_absolute():
        return None
    return _resolve_component(base, f"./{relative}")


def _hook_document(plugin: Path, manifest: dict) -> dict:
    value = manifest.get("hooks")
    if isinstance(value, dict):
        return {"hooks": value}
    if isinstance(value, str):
        path = _resolve_component(plugin, value)
        if path is None:
            raise AuditError(f"hook path escapes plugin root: {value}")
        return _load_json(path)
    default_path = plugin / "hooks" / "hooks.json"
    if default_path.is_file():
        return _load_json(default_path)
    return {"hooks": {}}


def _hook_events(document: dict) -> dict[str, list[dict]]:
    hooks = document.get("hooks", document)
    if not isinstance(hooks, dict):
        return {}
    return {
        event: groups
        for event, groups in hooks.items()
        if isinstance(event, str) and isinstance(groups, list)
    }


def _files_count(plugin: Path, directory: str) -> int:
    root = plugin / directory
    return (
        sum(
            1
            for path in root.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
        )
        if root.is_dir()
        else 0
    )


def _frontmatter_value(path: Path, key: str) -> str | None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = re.match(rf"^{re.escape(key)}\s*:\s*(.*?)\s*$", line)
        if match:
            return match.group(1).split("#", 1)[0].strip().strip("\"'")
    return None


def _owner_skill(path: Path, skills_root: Path) -> Path | None:
    for ancestor in (path.parent, *path.parents):
        if ancestor == skills_root.parent:
            break
        candidate = ancestor / "SKILL.md"
        if candidate.is_file() and candidate.parent.parent == skills_root:
            return candidate
    return None


def _runtime_root_contract_missing(plugin: Path, owner_body: str, *, has_prompts: bool = True) -> list[str]:
    """完成した言語別の契約、または既存の共有契約を照合する。"""
    body = owner_body.split("---", 2)[-1] if owner_body.startswith("---") else owner_body
    # 旧来の混在した表記は、保存済みスキルとの互換用に受け付ける。
    alternatives = (
        RUNTIME_ROOT_CONTRACT_TOKENS_EN,
        RUNTIME_ROOT_CONTRACT_TOKENS_JA,
        RUNTIME_ROOT_CONTRACT_TOKENS,
    )
    inline_missing = min(
        (
            [token for token in tokens if token not in body and (has_prompts or "`prompts/`" not in token)]
            for tokens in alternatives
        ),
        key=len,
    )
    if not inline_missing:
        return []
    if not any(h in body for h in ("## Runtime root contract", "## 実行時のルートの決め方")):
        return inline_missing
    if RUNTIME_ROOT_CANONICAL_REF not in owner_body:
        return inline_missing

    canonical_path = (
        plugin
        / "skills"
        / "ref-cross-platform-runtime"
        / "references"
        / "runtime-portability.md"
    )
    try:
        canonical_body = canonical_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return [f"canonical contract unreadable: {canonical_path.relative_to(plugin)}"]
    return [
        f"canonical:{token}"
        for token in RUNTIME_ROOT_CANONICAL_TOKENS
        if token not in canonical_body
    ]


def _portable_root_violations(plugin: Path) -> list[dict]:
    violations: list[dict] = []
    runtime_owners: set[Path] = set()
    candidates: list[Path] = []
    skills_root = plugin / "skills"
    for skill in skills_root.glob("*/SKILL.md") if skills_root.is_dir() else []:
        candidates.append(skill)
    for prompt in skills_root.glob("*/prompts/**/*") if skills_root.is_dir() else []:
        if prompt.is_file() and prompt.suffix in TEXT_SUFFIXES:
            candidates.append(prompt)
    for path in sorted(set(candidates)):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        fence = ""
        for line_no, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("```"):
                marker = stripped[3:].strip().lower()
                fence = "" if fence else marker
                continue
            executable_fence = fence in {"bash", "sh", "shell", "zsh", "console"}
            executable_line = executable_fence or bool(EXECUTABLE_RE.search(line))
            if executable_line and LITERAL_ROOT_PLACEHOLDER_RE.search(line):
                rel = path.relative_to(plugin).as_posix()
                violations.append(
                    _violation(
                        "literal_runtime_root_placeholder",
                        "executable skill/prompt path must not pass a literal root placeholder to shell",
                        path=f"{rel}:{line_no}",
                    )
                )
            if not executable_line or not ({"PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT"} & set(re.findall(r"(?:CLAUDE_)?PLUGIN_ROOT", line))):
                continue
            owner = _owner_skill(path, skills_root)
            if owner is not None:
                runtime_owners.add(owner)
            if "CLAUDE_PLUGIN_ROOT" in line and not DUAL_ROOT_RE.search(line):
                rel = path.relative_to(plugin).as_posix()
                violations.append(
                    _violation(
                        "bare_claude_plugin_root",
                        "executable skill/prompt path requires ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}} or self-resolution",
                        path=f"{rel}:{line_no}",
                    )
                )
    for owner in sorted(runtime_owners):
        rel = owner.relative_to(plugin).as_posix()
        if _frontmatter_value(owner, "runtime_root_policy") != RUNTIME_ROOT_POLICY:
            violations.append(
                _violation(
                    "runtime_root_policy_missing",
                    "owner skill of an executable plugin-root path requires runtime_root_policy: host-skill-path",
                    path=rel,
                )
            )
            continue
        try:
            body = owner.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            body = ""
        missing = _runtime_root_contract_missing(plugin, body, has_prompts=(owner.parent / "prompts").is_dir())
        ja_choice = "## 選んだ深さでの改善の実行" in body
        en_choice = "## Post-choice selected improvement execution" in body
        if (ja_choice and "## Runtime root contract" in body) or (en_choice and "## 実行時のルートの決め方" in body):
            missing.append("runtime root contract language mismatch")
        if missing:
            violations.append(
                _violation(
                    "runtime_root_contract_missing",
                    "owner skill runtime root body contract is incomplete: " + ", ".join(missing),
                    path=rel,
                )
            )
    return violations


def _marketplace_entry(repo: Path, slug: str) -> dict | None:
    entries = _marketplace_plugins(repo)
    matches = [entry for entry in entries if isinstance(entry, dict) and entry.get("name") == slug]
    return matches[0] if len(matches) == 1 else None


def _validate_alternatives(
    repo: Path,
    *,
    plugin: Path,
    actual: dict[str, list[str]],
    contract: dict,
    violations: list[dict],
) -> None:
    alternatives = contract.get("codex_alternatives")
    if not isinstance(alternatives, dict):
        violations.append(_violation("codex_alternatives_missing", "codex_alternatives object is required"))
        alternatives = {}
    skills = set(actual["skills"])
    for kind in ("commands", "agents"):
        mapping = alternatives.get(kind)
        if not isinstance(mapping, dict):
            mapping = {}
        for extra in sorted(set(mapping) - set(actual[kind])):
            violations.append(
                _violation(
                    "semantic_alternative_orphan",
                    f"{kind[:-1]} alternative has no matching Claude surface: {extra}",
                )
            )
        for name in actual[kind]:
            route = mapping.get(name)
            code = f"{kind[:-1]}_alternative_missing"
            if route is None:
                violations.append(_violation(code, f"{kind[:-1]} {name} has no explicit Codex skill alternative"))
                continue
            required = {"relation", "purpose", "arguments", "effect", "discovery", "owner_route"}
            if not isinstance(route, dict) or set(route) != required:
                violations.append(
                    _violation(
                        "semantic_alternative_invalid",
                        f"{kind[:-1]} {name} requires structured relation/purpose/arguments/effect/discovery/owner_route",
                    )
                )
                continue
            purpose = route.get("purpose")
            relation = route.get("relation")
            arguments = route.get("arguments")
            effect = route.get("effect")
            discovery = route.get("discovery")
            owner_route = route.get("owner_route")
            structural = (
                isinstance(relation, str)
                and bool(relation.strip())
                and isinstance(purpose, str)
                and bool(purpose.strip())
                and isinstance(arguments, dict)
                and set(arguments) == {"policy", "notes"}
                and all(isinstance(arguments.get(key), str) and arguments[key].strip() for key in arguments)
                and isinstance(effect, dict)
                and set(effect) == {"policy", "notes"}
                and all(isinstance(effect.get(key), str) and effect[key].strip() for key in effect)
                and isinstance(discovery, dict)
                and set(discovery) == {"kind", "entry_points"}
                and discovery.get("kind") == "skill"
                and isinstance(discovery.get("entry_points"), list)
                and bool(discovery["entry_points"])
                and all(isinstance(item, str) and item for item in discovery["entry_points"])
                and len(discovery["entry_points"]) == len(set(discovery["entry_points"]))
                and isinstance(owner_route, dict)
                and set(owner_route) == {"plugin", "entry_points"}
                and isinstance(owner_route.get("plugin"), str)
                and bool(owner_route["plugin"])
                and isinstance(owner_route.get("entry_points"), list)
                and bool(owner_route["entry_points"])
                and all(isinstance(item, str) and item for item in owner_route["entry_points"])
                and len(owner_route["entry_points"]) == len(set(owner_route["entry_points"]))
                and discovery["entry_points"] == owner_route["entry_points"]
            )
            if not structural:
                violations.append(
                    _violation(
                        "semantic_alternative_invalid",
                        f"{kind[:-1]} {name} semantic route fields are incomplete or inconsistent",
                    )
                )
                continue
            owner = owner_route["plugin"]
            targets = owner_route["entry_points"]
            dependencies = contract.get("depends_on")
            if owner != plugin.name and owner not in (
                dependencies if isinstance(dependencies, list) else []
            ):
                violations.append(
                    _violation(
                        "semantic_owner_dependency_missing",
                        f"{kind[:-1]} {name} routes to {owner} without depends_on edge",
                    )
                )
            resolved_owner = _owner_declared_skills(
                repo,
                owner,
                self_slug=plugin.name,
                violations=violations,
                code="semantic_owner_entry_point_missing",
            )
            if resolved_owner is None:
                continue
            owner_plugin, declared = resolved_owner
            owner_actual = set(_surface_names(owner_plugin, "skills"))
            missing = sorted(
                target
                for target in targets
                if target not in declared or target not in owner_actual
            )
            if missing:
                violations.append(
                    _violation(
                        "semantic_owner_entry_point_missing",
                        f"{kind[:-1]} {name} owner route is not a declared, reachable skill: {missing}",
                    )
                )
    library_files = sum(_files_count(plugin, name) for name in ("scripts", "config", "assets"))
    domain_skills = {name for name in skills if name != "run-skill-feedback"}
    if library_files and not domain_skills:
        target = alternatives.get("library_entry_skill")
        if not isinstance(target, str) or target not in skills:
            violations.append(
                _violation(
                    "library_entry_skill_missing",
                    "scripts/config/assets require a user-reachable domain skill",
                )
            )


def _codex_alternatives(repo: Path, slug: str, contract: dict) -> dict:
    inline = contract.get("codex_alternatives")
    return inline if isinstance(inline, dict) else {}


def _validate_hook_parity(
    *,
    plugin: Path,
    claude: dict,
    codex: dict,
    alternatives: dict,
    actual_skills: set[str],
    violations: list[dict],
) -> dict:
    try:
        claude_events = _hook_events(_hook_document(plugin, claude))
        codex_events = _hook_events(_hook_document(plugin, codex))
    except AuditError as exc:
        violations.append(
            _violation(
                "hook_document_invalid",
                str(exc),
                input_error=isinstance(exc, InputUnreadableError),
            )
        )
        return {"claude_events": [], "codex_events": []}
    omissions = alternatives.get("hook_omissions", {})
    if not isinstance(omissions, dict):
        omissions = {}
    missing_events = set(claude_events) - set(codex_events)
    for event in sorted(set(omissions) - missing_events):
        violations.append(
            _violation(
                "hook_omission_orphan",
                f"hook omission is declared but Codex exposes the event: {event}",
            )
        )
    for event in sorted(missing_events):
        omission = omissions.get(event)
        valid = isinstance(omission, dict) and isinstance(omission.get("reason"), str) and bool(
            omission["reason"].strip()
        )
        if valid:
            replacement_events = omission.get("replacement_events", [])
            replacement_skill = omission.get("replacement_skill")
            event_valid = isinstance(replacement_events, list) and any(
                isinstance(item, str) and item in codex_events for item in replacement_events
            )
            skill_valid = isinstance(replacement_skill, str) and replacement_skill in actual_skills
            valid = event_valid or skill_valid
        if not valid:
            violations.append(
                _violation(
                    "hook_omission_missing",
                    f"Claude hook event {event} is absent from Codex without a usable omission contract",
                )
            )
    for event, groups in codex_events.items():
        for group in groups:
            hooks = group.get("hooks", []) if isinstance(group, dict) else []
            if not isinstance(hooks, list):
                violations.append(
                    _violation("hook_command_invalid", f"Codex hook {event} has a non-array hooks field")
                )
                continue
            for hook in hooks:
                if not isinstance(hook, dict) or hook.get("type") != "command":
                    continue
                command = hook.get("command")
                if not isinstance(command, str) or not command.strip():
                    violations.append(
                        _violation("hook_command_invalid", f"Codex hook {event} has no command")
                    )
                    continue
                if "CLAUDE_PLUGIN_ROOT" in command and "PLUGIN_ROOT" not in command:
                    violations.append(
                        _violation(
                            "hook_command_nonportable",
                            f"Codex hook {event} uses bare CLAUDE_PLUGIN_ROOT",
                        )
                    )
                matches = list(HOOK_PATH_RE.finditer(command))
                if "PLUGIN_ROOT" in command and not matches:
                    violations.append(
                        _violation(
                            "hook_command_unreachable",
                            f"Codex hook {event} plugin-root command has no resolvable script path",
                        )
                    )
                for match in matches:
                    target = (plugin / match.group("path")).resolve()
                    try:
                        target.relative_to(plugin.resolve())
                    except ValueError:
                        target = Path()
                    if not target.is_file():
                        violations.append(
                            _violation(
                                "hook_command_unreachable",
                                f"Codex hook {event} command target is missing: {match.group('path')}",
                            )
                        )
    return {
        "claude_events": sorted(claude_events),
        "codex_events": sorted(codex_events),
        "omitted_events": sorted(set(claude_events) - set(codex_events)),
    }


def _validate_component_parity(
    *,
    plugin: Path,
    claude: dict,
    codex: dict,
    alternatives: dict,
    actual_skills: set[str],
    violations: list[dict],
) -> dict:
    omissions = alternatives.get("component_omissions", {})
    if not isinstance(omissions, dict):
        omissions = {}
    report: dict[str, dict[str, bool]] = {}
    for field in ("mcpServers", "apps"):
        claude_present = claude.get(field) is not None
        codex_present = codex.get(field) is not None
        report[field] = {"claude": claude_present, "codex": codex_present}
        for platform, manifest in (("Claude", claude), ("Codex", codex)):
            value = manifest.get(field)
            if not isinstance(value, str):
                continue
            resolved = _resolve_component(plugin, value)
            if resolved is None or not resolved.exists():
                violations.append(
                    _violation(
                        "component_unreachable",
                        f"{platform} {field} path is missing or escapes: {value}",
                    )
                )
        if not claude_present or codex_present:
            continue
        omission = omissions.get(field)
        valid = isinstance(omission, dict) and isinstance(omission.get("reason"), str)
        valid = bool(valid and omission["reason"].strip())
        replacement_skill = omission.get("replacement_skill") if isinstance(omission, dict) else None
        valid = valid and isinstance(replacement_skill, str) and replacement_skill in actual_skills
        if not valid:
            violations.append(
                _violation(
                    "component_alternative_missing",
                    f"Claude {field} is absent from Codex without a reachable skill alternative",
                )
            )
    return report


def audit_plugin(repo_root: Path, plugin: Path) -> dict:
    """1 plugin を監査する。repo 全体の入力不正 (marketplace) だけは AuditError で呼び出し元へ返す。"""

    try:
        return _audit_plugin(repo_root, plugin)
    except (TypeError, AttributeError, KeyError, ValueError) as exc:
        # 型の点検をすり抜けた入力の崩れ。traceback で止めず、この plugin を ERROR として残りを続ける。
        return {
            "plugin": Path(plugin).resolve().name,
            "violations": [
                _violation(
                    "input_shape_unhandled",
                    f"input shape could not be audited: {type(exc).__name__}: {exc}",
                    input_error=True,
                )
            ],
            "verdict": "ERROR",
        }


def _audit_plugin(repo_root: Path, plugin: Path) -> dict:
    repo = Path(repo_root).resolve()
    plugin = Path(plugin).resolve()
    slug = plugin.name
    violations: list[dict] = []
    actual = {kind: _surface_names(plugin, kind) for kind in SURFACE_DIRS}
    inventory = {
        **{kind: len(names) for kind, names in actual.items()},
        "scripts": _files_count(plugin, "scripts"),
        "mcp": 0,
        "apps": 0,
        "config_assets_references": sum(
            _files_count(plugin, name) for name in ("config", "assets", "references")
        ),
    }
    try:
        claude = _load_json(plugin / ".claude-plugin" / "plugin.json")
        codex = _load_json(plugin / ".codex-plugin" / "plugin.json")
    except AuditError as exc:
        violations.append(
            _violation(
                "manifest_missing_or_invalid",
                str(exc),
                input_error=isinstance(exc, InputUnreadableError),
            )
        )
        return {
            "plugin": slug,
            "inventory": inventory,
            "violations": violations,
            "verdict": _verdict(violations),
        }
    for field in SHARED_MANIFEST_FIELDS:
        if claude.get(field) != codex.get(field):
            violations.append(_violation("manifest_metadata_drift", f"shared field differs: {field}"))
    skills_path = _resolve_component(plugin, codex.get("skills"))
    if skills_path != (plugin / "skills").resolve() or not skills_path.is_dir():
        violations.append(_violation("codex_skills_unreachable", "Codex manifest must reference existing ./skills/"))
    for field in ("hooks", "mcpServers", "apps"):
        value = codex.get(field)
        if isinstance(value, str):
            resolved = _resolve_component(plugin, value)
            if resolved is None or not resolved.exists():
                violations.append(_violation("codex_component_unreachable", f"{field} path is missing or escapes: {value}"))
        inventory["mcp"] += int(field == "mcpServers" and (value is not None or claude.get(field) is not None))
        inventory["apps"] += int(field == "apps" and (value is not None or claude.get(field) is not None))
    entry = _marketplace_entry(repo, slug)
    expected_source = {"source": "local", "path": f"./plugins/{slug}"}
    if entry is None or entry.get("source") != expected_source:
        violations.append(_violation("codex_marketplace_unreachable", "marketplace entry/source.path mismatch"))
    contract_path = plugin / "references" / "package-contract.json"
    try:
        contract = _load_json(contract_path)
    except AuditError as exc:
        violations.append(
            _violation(
                "package_contract_missing",
                str(exc),
                input_error=isinstance(exc, InputUnreadableError),
            )
        )
        contract = {}
    violations.extend(_contract_shape_errors(contract, label="package contract"))
    if contract.get("plugin_name") != slug:
        violations.append(_violation("package_contract_plugin_mismatch", "package contract plugin_name mismatch"))
    entry_points = contract.get("entry_points")
    if not isinstance(entry_points, dict):
        violations.append(_violation("entry_points_missing", "package contract entry_points object is required"))
        entry_points = {}
    for kind in SURFACE_DIRS:
        declared = entry_points.get(kind)
        if isinstance(declared, list):
            # 文字列でない要素は _contract_shape_errors が報告済み。ここでは照合から外す。
            declared = [name for name in declared if isinstance(name, str)]
        declared_set = set(declared) if isinstance(declared, list) else set()
        missing_declared = sorted(declared_set - set(actual[kind]))
        omitted_actual = sorted(set(actual[kind]) - declared_set)
        if not isinstance(declared, list) or missing_declared or omitted_actual:
            violations.append(
                _violation(
                    "entry_point_inventory_drift",
                    f"{kind} declared-not-actual={missing_declared} actual-not-declared={omitted_actual}",
                )
            )
        if isinstance(declared, list) and len(declared) != len(declared_set):
            violations.append(
                _violation("entry_point_duplicate", f"{kind} contains duplicate entry points")
            )
    composition, composition_error = _composition_surfaces(plugin, actual["hooks"])
    if composition_error:
        violations.append(_violation("composition_missing", composition_error))
    else:
        for kind in SURFACE_DIRS:
            declared = composition[kind]
            if set(declared) != set(actual[kind]):
                violations.append(
                    _violation(
                        "composition_surface_drift",
                        f"{kind} composition={sorted(set(declared))} actual={sorted(actual[kind])}",
                    )
                )
    dependencies = contract.get("depends_on")
    if not isinstance(dependencies, list):
        violations.append(_violation("dependency_contract_missing", "depends_on array is required"))
    else:
        known = _marketplace_names(repo)
        for dependency in dependencies:
            if not isinstance(dependency, str):
                continue  # _contract_shape_errors が入力エラーとして報告済み
            if dependency not in known:
                violations.append(_violation("dependency_unreachable", f"dependency not in Codex marketplace: {dependency}"))
    runtime_dependencies = contract.get("runtime_dependencies")
    if not isinstance(runtime_dependencies, list):
        violations.append(
            _violation("runtime_dependency_contract_missing", "runtime_dependencies array is required")
        )
        runtime_dependencies = []
    seen_runtime: set[str] = set()
    for item in runtime_dependencies:
        if not isinstance(item, dict):
            violations.append(
                _violation("runtime_dependency_invalid", "runtime dependency must be an object")
            )
            continue
        required = {
            "capability", "owner", "classification", "local_path",
            "owner_route", "required_entry_point", "purpose",
        }
        classification = item.get("classification")
        if set(item) != required or not isinstance(classification, str) or classification not in {
            "owned-vendored", "runtime"
        }:
            violations.append(
                _violation("runtime_dependency_invalid", "runtime dependency fields/classification are invalid")
            )
            continue
        capability = item.get("capability")
        owner = item.get("owner")
        local_path = item.get("local_path")
        owner_route = item.get("owner_route")
        required_entry = item.get("required_entry_point")
        if not all(isinstance(value, str) and value for value in (
            capability, owner, local_path, owner_route, required_entry, item.get("purpose")
        )):
            violations.append(
                _violation("runtime_dependency_invalid", "runtime dependency string field is empty")
            )
            continue
        if capability in seen_runtime:
            violations.append(
                _violation("runtime_dependency_invalid", f"duplicate runtime capability: {capability}")
            )
        seen_runtime.add(capability)
        local_target = _contained_path(plugin, local_path)
        if local_target is None or not local_target.exists():
            violations.append(
                _violation(
                    "runtime_dependency_local_missing",
                    f"local vendored route is missing or escapes the plugin: {local_path}",
                )
            )
        resolved_owner = _owner_declared_skills(
            repo,
            owner,
            self_slug=slug,
            violations=violations,
            code="runtime_dependency_owner_route_missing",
        )
        if resolved_owner is None:
            continue
        owner_plugin, owner_skills = resolved_owner
        owner_skill = _contained_path(owner_plugin, f"{owner_route}/SKILL.md")
        if (
            owner_skill is None
            or not owner_skill.is_file()
            or required_entry not in owner_skills
            or Path(owner_route).name != required_entry
        ):
            violations.append(
                _violation(
                    "runtime_dependency_owner_route_missing",
                    f"owner route/required entry point is unresolved: {owner}/{owner_route}",
                )
            )
        if owner != slug and owner not in (dependencies if isinstance(dependencies, list) else []):
            violations.append(
                _violation(
                    "runtime_dependency_edge_missing",
                    f"runtime owner {owner} is absent from depends_on",
                )
            )
    if slug != "harness-creator" and "run-skill-feedback" in actual["skills"]:
        matches = [
            item for item in runtime_dependencies
            if isinstance(item, dict)
            and item.get("capability") == "run-skill-feedback"
            and item.get("owner") == "harness-creator"
            and item.get("classification") == "owned-vendored"
        ]
        if len(matches) != 1:
            violations.append(
                _violation(
                    "vendored_feedback_boundary_missing",
                    "run-skill-feedback requires one owned-vendored harness-creator runtime declaration",
                )
            )
    alternatives = _codex_alternatives(repo, slug, contract)
    parity_contract = dict(contract)
    parity_contract["codex_alternatives"] = alternatives
    _validate_alternatives(
        repo,
        plugin=plugin,
        actual=actual,
        contract=parity_contract,
        violations=violations,
    )
    hook_report = _validate_hook_parity(
        plugin=plugin,
        claude=claude,
        codex=codex,
        alternatives=alternatives,
        actual_skills=set(actual["skills"]),
        violations=violations,
    )
    component_report = _validate_component_parity(
        plugin=plugin,
        claude=claude,
        codex=codex,
        alternatives=alternatives,
        actual_skills=set(actual["skills"]),
        violations=violations,
    )
    violations.extend(_portable_root_violations(plugin))
    return {
        "plugin": slug,
        "inventory": inventory,
        "surfaces": actual,
        "hooks": hook_report,
        "components": component_report,
        "violations": violations,
        "verdict": _verdict(violations),
    }


def discover_plugins(repo_root: Path) -> list[Path]:
    root = Path(repo_root).resolve() / "plugins"
    return [
        path
        for path in sorted(root.iterdir() if root.is_dir() else [])
        if path.is_dir() and (path / ".claude-plugin" / "plugin.json").is_file()
    ]


def _dependency_graph(repo: Path, plugins: list[Path]) -> tuple[dict[str, list[str]], dict[str, list[dict]]]:
    """Load the explicit package graph and return per-plugin resolution failures."""
    slugs = {plugin.name for plugin in plugins}
    entries = {
        item.get("name"): item
        for item in _marketplace_plugins(repo)
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    graph: dict[str, list[str]] = {}
    failures: dict[str, list[dict]] = {slug: [] for slug in slugs}
    for plugin in plugins:
        slug = plugin.name
        try:
            contract = _load_json(
                plugin / "references" / "package-contract.json", required=False
            )
        except AuditError as exc:
            graph[slug] = []
            failures[slug].append(
                _violation(
                    "dependency_contract_invalid",
                    str(exc),
                    input_error=isinstance(exc, InputUnreadableError),
                )
            )
            continue
        dependencies = contract.get("depends_on", [])
        if not isinstance(dependencies, list):
            graph[slug] = []
            continue
        graph[slug] = sorted({item for item in dependencies if isinstance(item, str)})
        if len(graph[slug]) != len(dependencies):
            failures[slug].append(
                _violation("dependency_contract_invalid", "depends_on must contain unique plugin names")
            )
        for dependency in graph[slug]:
            entry = entries.get(dependency)
            expected_source = {"source": "local", "path": f"./plugins/{dependency}"}
            if dependency not in slugs or not isinstance(entry, dict) or entry.get("source") != expected_source:
                failures[slug].append(
                    _violation(
                        "dependency_unreachable",
                        f"dependency closure cannot resolve {dependency} from the Codex catalog",
                    )
                )
    return graph, failures


def _dependency_scc(graph: dict[str, list[str]]) -> list[dict]:
    """Return deterministic, fully declared dependency SCC co-install groups."""
    index = 0
    indices: dict[str, int] = {}
    lowlinks: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    components: list[list[str]] = []

    def visit(node: str) -> None:
        nonlocal index
        indices[node] = index
        lowlinks[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)
        for dependency in graph.get(node, []):
            if dependency not in graph:
                continue
            if dependency not in indices:
                visit(dependency)
                lowlinks[node] = min(lowlinks[node], lowlinks[dependency])
            elif dependency in on_stack:
                lowlinks[node] = min(lowlinks[node], indices[dependency])
        if lowlinks[node] != indices[node]:
            return
        component: list[str] = []
        while True:
            member = stack.pop()
            on_stack.remove(member)
            component.append(member)
            if member == node:
                break
        components.append(sorted(component))

    for node in sorted(graph):
        if node not in indices:
            visit(node)
    result: list[dict] = []
    for members in sorted(components):
        member_set = set(members)
        has_cycle = len(members) > 1 or any(node in graph.get(node, []) for node in members)
        if not has_cycle:
            continue
        edges = [
            {"from": node, "to": dependency}
            for node in members
            for dependency in graph.get(node, [])
            if dependency in member_set
        ]
        result.append(
            {
                "members": members,
                "edges": edges,
                "catalog": ".agents/plugins/marketplace.json",
                "resolvable": True,
            }
        )
    return result


def audit_repo(repo_root: Path, slugs: list[str] | None = None) -> dict:
    repo = Path(repo_root).resolve()
    if not repo.is_dir():
        raise AuditError(f"repo root is not a directory: {repo}")
    discovered = discover_plugins(repo)
    if not discovered:
        raise AuditError(f"no plugin with .claude-plugin/plugin.json under {repo / 'plugins'}")
    # marketplace は全 plugin の照合に使う。読めなければ plugin ごとではなく repo の入力不正として止める。
    _marketplace_plugins(repo)
    selected = discovered
    if slugs:
        wanted = {Path(item.rstrip("/")).name for item in slugs}
        selected = [path for path in selected if path.name in wanted]
        missing = sorted(wanted - {path.name for path in selected})
        if missing:
            raise AuditError(f"unknown plugin(s): {', '.join(missing)}")
    reports = [audit_plugin(repo, plugin) for plugin in selected]
    graph, dependency_failures = _dependency_graph(repo, discovered)
    for report in reports:
        report["dependencies"] = graph.get(report["plugin"], [])
        report["violations"].extend(dependency_failures.get(report["plugin"], []))
        report["verdict"] = _verdict(report["violations"])
    error_count = sum(item["verdict"] == "ERROR" for item in reports)
    fail_count = sum(item["verdict"] != "PASS" for item in reports)
    return {
        "plugin_count": len(reports),
        "pass_count": len(reports) - fail_count,
        # fail_count は PASS 以外の数 (ERROR を含む)。error_count はそのうち入力を読めなかった数。
        "fail_count": fail_count,
        "error_count": error_count,
        "dependency_scc": _dependency_scc(graph),
        "plugins": reports,
        "verdict": "ERROR" if error_count else ("FAIL" if fail_count else "PASS"),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--plugin", action="append", default=[])
    parser.add_argument("--all", action="store_true")
    parser.add_argument(
        "--json", action="store_true", help="互換のため受け付ける。出力は常に JSON"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.all and args.plugin:
        print("--all and --plugin cannot be combined", file=sys.stderr)
        return 2
    try:
        report = audit_repo(args.repo_root, None if args.all or not args.plugin else args.plugin)
    except AuditError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return {"PASS": 0, "FAIL": 1}.get(report["verdict"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
