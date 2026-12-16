#!/usr/bin/env python3
# /// script
# name: sync-codex-agents
# purpose: plugin の Claude subagent 定義 (agents/*.md) から Codex の project custom agent (.codex/agents/<name>.toml) を決定論生成し、check / dry-run / apply する。
# inputs:
#   - argv: [--repo-root PATH] [--plugin NAME (既定 harness-creator) | --all (agents/*.md を持つ全 plugin)] [--target-dir PATH (既定 <repo-root>/.codex/agents)] [--apply|--check|--dry-run (既定 check)] [--json]
# outputs:
#   - stdout: 1 行の要約 (既定) / JSON report (--json)。--dry-run は書く予定の差分も出す。
#   - write: --apply のときだけ <target-dir>/<agent>.toml。印 `# HARNESS_CODEX_AGENT=<plugin>` の付いたファイルだけを書き、印付きで定義が消えたものは消す。--check/--dry-run は書かない。
#   - exit: 0=noop/synced / 1=drift (check・dry-run) / 2=conflict (印の無い・別 plugin のファイル、同じ name の custom agent、symlink) と usage error / 3=agent 定義を読めない・不正
# contexts: [C, E]
# network: false
# write-scope: <target-dir>/*.toml のうち自分の印が付いたものだけ (既定 .codex/agents)。印の無いファイル (例 app-orchestrator.toml)・他の .codex・~/.codex は read-only。
# dependencies: []
# requires-python: ">=3.11"
# ///
"""Claude の subagent 定義を Codex の project custom agent へ写す。

Codex の custom agent は `.codex/agents/*.toml` (project) か `~/.codex/agents/` (個人)
に置く 1 ファイル 1 agent の TOML で、必須は name / description /
developer_instructions の 3 つ。plugin からは配れないので、repo に置く写しを
この script が正本 (`plugins/<plugin>/agents/*.md`) から作る。

写し方は services/plugin-mcp/runtime/runtime.py の `codex_agent_text` と同じ形に
揃える。ファイル名は Claude の name (`elegant-initial-draft-evaluator.toml`)、TOML の name は
`-` を `_` にしたもの (`elegant_reset_observer`)。model・sandbox_mode・approval_policy
は書かず、親の session から引き継ぐ (custom agent 側では権限を広げない)。

Claude の frontmatter のうち Codex で表せないもの:

- `tools`: Codex は custom agent ごとに道具を許可リストで絞れない。sandbox と承認は
  親から引き継がれ、custom agent の指示は「編集しない」と頼めても read-only sandbox
  にはならない。`features.shell_tool = false` は shell を丸ごと止め、Codex がファイル
  を読む手段も失うので使わない。代わりに tools の範囲を developer_instructions に書く。
- `model`: `inherit` と未指定は key を書かない (親の model を使う)。それ以外の値は
  Claude の model 名で Codex の model には写せないので、書かずに warning を返す。
- `context_isolation` などの独自 key と公式の `isolation`: Codex の custom agent は常に
  別の thread で動き、worktree の指定も持たないので写さない。

所有は 1 行目の印で決める。印の無いファイル・別 plugin の印のファイルは触らず
conflict にする。同じ `name` の custom agent が別ファイルにあるときも conflict
(Codex がどちらを使うか決まらないため)。--apply は conflict が 1 件でもあれば
何も書かない。書くときは全ファイルを一時ファイル経由で置き換え、途中で失敗したら
書く前の状態へ戻す。
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = "1.0.0"
AGENT_MARK = "HARNESS_CODEX_AGENT"
SCRIPT_REL = "plugins/harness-creator/scripts/sync-codex-agents.py"
DEFAULT_PLUGIN = "harness-creator"
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?\r?\n)?---[ \t]*(?:\r?\n|\Z)", re.S)
AGENT_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
TOP_KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):(.*)$")
# 書き込みを伴う Claude の道具。どれも無く Bash も無い agent は「読むだけ」と明記する。
WRITE_TOOLS = frozenset({"Edit", "MultiEdit", "Write", "NotebookEdit"})
BASH_PATTERN_RE = re.compile(r"^Bash\((.+)\)$")
INHERITED_MODELS = frozenset({"", "inherit"})
# 同じ name の custom agent は組み込みを上書きする (docs codex_subagents.md「Custom agents」)。
BUILT_IN_AGENT_NAMES = frozenset({"default", "worker", "explorer"})

EXIT_OK = 0
EXIT_DRIFT = 1
EXIT_CONFLICT = 2
EXIT_INVALID = 3


class ContractError(Exception):
    """agent 定義を読めない・不正 (exit 3)。"""


@dataclass(frozen=True)
class AgentDef:
    source: str  # repo 相対
    name: str  # Claude の name
    description: str
    tools: tuple[str, ...]
    model: str
    body: str
    effort: str = ""

    @property
    def codex_name(self) -> str:
        return self.name.replace("-", "_")

    @property
    def filename(self) -> str:
        return f"{self.name}.toml"


# ─────────────────── frontmatter ───────────────────
def _scalar(raw: str, *, key: str, source: str) -> str:
    """1 行の YAML scalar を読む。block scalar (| >) は読まずに不正とする。"""
    value = raw.strip()
    if value.startswith(("|", ">")):
        raise ContractError(f"{source}: {key} が block scalar です (1 行で書いてください)")
    if value[:1] in {'"', "'"}:
        quote = value[0]
        end = value.find(quote, 1)
        if end == -1:
            raise ContractError(f"{source}: {key} の引用符が閉じていません")
        inner = value[1:end]
        return inner.replace("''", "'") if quote == "'" else inner
    return value.split(" #", 1)[0].strip()


def _list_value(raw: str, continuation: list[str], *, key: str, source: str) -> tuple[str, ...]:
    """tools を `A, B` / `[A, B]` / block list のどれでも読む。"""
    inline = raw.strip()
    if inline.startswith("[") and inline.endswith("]"):
        items = inline[1:-1].split(",")
    elif inline:
        items = _scalar(inline, key=key, source=source).split(",")
    else:
        items = []
        for line in continuation:
            match = re.match(r"^\s*-\s*(.*?)\s*$", line)
            if not match:
                raise ContractError(f"{source}: {key} の list を読めません: {line!r}")
            items.append(_scalar(match.group(1), key=key, source=source))
    return tuple(item.strip().strip("\"'") for item in items if item.strip())


def parse_agent(path: Path, repo_root: Path) -> AgentDef:
    source = path.relative_to(repo_root).as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ContractError(f"{source}: 読めません ({exc})") from exc
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ContractError(f"{source}: frontmatter がありません")
    lines = (match.group(1) or "").splitlines()
    fields: dict[str, tuple[str, list[str]]] = {}
    current: str | None = None
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[:1] in {" ", "\t", "-"}:
            if current is not None:
                fields[current][1].append(line)
            continue
        top = TOP_KEY_RE.match(line)
        if not top:
            raise ContractError(f"{source}: frontmatter の行を読めません: {line!r}")
        current = top.group(1)
        fields[current] = (top.group(2), [])

    def required(key: str) -> str:
        if key not in fields:
            raise ContractError(f"{source}: frontmatter に {key} がありません")
        raw, rest = fields[key]
        if rest:
            raise ContractError(f"{source}: {key} は 1 行の文字列で書いてください")
        value = _scalar(raw, key=key, source=source)
        if not value:
            raise ContractError(f"{source}: {key} が空です")
        return value

    name = required("name")
    if not AGENT_NAME_RE.match(name):
        raise ContractError(f"{source}: name は英小文字・数字・- だけにしてください: {name!r}")
    description = required("description")
    tools: tuple[str, ...] = ()
    if "tools" in fields:
        raw, rest = fields["tools"]
        tools = _list_value(raw, rest, key="tools", source=source)
    model = ""
    if "model" in fields:
        raw, rest = fields["model"]
        if rest:
            raise ContractError(f"{source}: model は 1 行の文字列で書いてください")
        model = _scalar(raw, key="model", source=source)
    body = text[match.end():].replace("\r\n", "\n")
    effort = required("effort") if "effort" in fields else ""
    return AgentDef(source, name, description, tools, model, body, effort)


# ─────────────────── TOML ───────────────────
def toml_string(value: str, multiline: bool = False) -> str:
    """TOML の basic string の中身。runtime.py の toml_string と同じ escape。"""
    out = []
    for ch in value.replace("\r\n", "\n"):
        code = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\n" if multiline else "\\n")
        elif ch == "\t":
            out.append("\t" if multiline else "\\t")
        elif code < 0x20 or code == 0x7F:
            out.append(f"\\u{code:04X}")
        else:
            out.append(ch)
    return "".join(out)


def agent_marker(plugin: str) -> str:
    return f"# {AGENT_MARK}={plugin}"


def instruction_header(agent: AgentDef, plugin: str) -> list[str]:
    """Codex で強制できない Claude 側の制約を、指示として本文の前に置く。"""
    plugin_dir = f"plugins/{plugin}"
    lines = [
        f"この custom agent は Claude Code の subagent「{agent.name}」を Codex 向けに写したものです。"
        f"正本は {agent.source} で、{SCRIPT_REL} --apply で作り直します (この TOML を直接直さない)。",
        "本文の path は repo root から数えます。skill 名で始まる path (例: run-build-skill/scripts/…) は "
        f"{plugin_dir}/skills/ の下、${{CLAUDE_PLUGIN_ROOT}} と ${{PLUGIN_ROOT}} は {plugin_dir} です。",
        f"Claude 側の tools ({', '.join(agent.tools) or '指定なし'}) と model ({agent.model or '指定なし'}) は "
        "Codex では強制されません。sandbox と承認は親の session のものを使います。使う道具はこの tools の範囲に絞ります。",
    ]
    tool_names = {tool.split("(", 1)[0] for tool in agent.tools}
    bash_patterns = [m.group(1) for tool in agent.tools if (m := BASH_PATTERN_RE.match(tool))]
    if agent.tools and not (tool_names & WRITE_TOOLS) and "Bash" not in tool_names:
        lines.append(
            "この agent は読むだけの役です。ファイルを作る・直す・消す操作と、状態を変える shell コマンドは実行しません。"
            "それが必要になったら手を止め、親へ返します。"
        )
    elif bash_patterns and "Bash" not in agent.tools:
        lines.append(f"shell は {' / '.join(bash_patterns)} の形のコマンドだけに使います。")
    return lines


def render_toml(agent: AgentDef, plugin: str) -> str:
    instructions = "\n".join(instruction_header(agent, plugin)) + "\n\n" + agent.body.strip("\n") + "\n"
    effort = agent.effort if agent.effort in {"minimal", "low", "medium", "high", "xhigh", "max"} else ""
    setting = f'model_reasoning_effort = "{effort}"\n' if effort else ""
    text = (
        f"{agent_marker(plugin)}\n"
        f"# 正本: {agent.source}。{SCRIPT_REL} --apply で作る (手で直さない)。\n"
        "# model・sandbox_mode・approval_policy は書かず、親の session から引き継ぐ (権限を広げない)。\n"
        f'name = "{toml_string(agent.codex_name)}"\n'
        f'description = "{toml_string(agent.description)}"\n'
        f"{setting}"
        f'developer_instructions = """\n{toml_string(instructions, multiline=True)}"""\n'
    )
    # escape の誤りで Codex が読めない・別の値になるのを、書く前に読み戻して防ぐ。
    parsed = tomllib.loads(text)
    expected = {
        "name": agent.codex_name,
        "description": agent.description,
        "developer_instructions": instructions,
    }
    if effort:
        expected["model_reasoning_effort"] = effort
    if parsed != expected:
        raise ContractError(f"{agent.source}: 生成した TOML を読み戻すと値が変わります")
    return text


# ─────────────────── plan ───────────────────
def owner_of(path: Path) -> str | None:
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            head = [stream.readline().rstrip("\r\n") for _ in range(2)]
    except OSError:
        return None
    prefix = f"# {AGENT_MARK}="
    for line in head:
        if line.startswith(prefix):
            return line[len(prefix):]
    return None


def _display(path: Path, repo_root: Path) -> str:
    try:
        return path.relative_to(repo_root).as_posix()
    except ValueError:
        return path.as_posix()


def load_agents(repo_root: Path, plugin: str) -> list[AgentDef]:
    agents_dir = repo_root / "plugins" / plugin / "agents"
    if not agents_dir.is_dir():
        raise ContractError(f"plugins/{plugin}/agents がありません")
    agents = [parse_agent(path, repo_root) for path in sorted(agents_dir.glob("*.md"))]
    seen: dict[str, str] = {}
    for agent in agents:
        if agent.codex_name in BUILT_IN_AGENT_NAMES:
            raise ContractError(
                f"{agent.source}: Codex の name {agent.codex_name!r} は組み込み agent を上書きするので使えません"
            )
        if agent.codex_name in seen:
            raise ContractError(
                f"Codex の name {agent.codex_name!r} が {seen[agent.codex_name]} と {agent.source} で重なります"
            )
        seen[agent.codex_name] = agent.source
    return agents


def build_plan(repo_root: Path, plugin: str, target_dir: Path) -> dict:
    agents = load_agents(repo_root, plugin)
    rows: list[dict] = []
    conflicts: list[str] = []
    warnings: list[str] = []
    if target_dir.is_symlink():
        conflicts.append(f"{_display(target_dir, repo_root)}: symlink の dir には書きません")
    for agent in agents:
        if agent.model not in INHERITED_MODELS:
            warnings.append(
                f"{agent.source}: model {agent.model!r} は Codex の model に写せないので書きません (親の model を使います)"
            )
        path = target_dir / agent.filename
        text = render_toml(agent, plugin)
        if path.is_symlink() or (path.exists() and not path.is_file()):
            state = "conflict"
            conflicts.append(f"{_display(path, repo_root)}: 通常のファイルではありません")
        elif not path.exists():
            state = "missing"
        elif owner_of(path) != plugin:
            state = "conflict"
            other = owner_of(path)
            conflicts.append(
                f"{_display(path, repo_root)}: "
                + (f"plugin {other} の印のファイルです" if other else "印の無いファイルです (手書きか別の仕組みのもの)")
            )
        else:
            current = path.read_text(encoding="utf-8", errors="replace")
            state = "installed" if current == text else "outdated"
        rows.append({
            "source": agent.source,
            "file": _display(path, repo_root),
            "name": agent.codex_name,
            "state": state,
            "_path": path,
            "_text": text,
        })
    wanted_files = {row["_path"].name for row in rows}
    wanted_names = {row["name"]: row["file"] for row in rows}
    stale: list[Path] = []
    if target_dir.is_dir() and not target_dir.is_symlink():
        for path in sorted(target_dir.glob("*.toml")):
            if path.name in wanted_files or path.is_symlink() or not path.is_file():
                continue
            owner = owner_of(path)
            if owner == plugin:
                stale.append(path)
                continue
            try:
                other_name = tomllib.loads(path.read_text(encoding="utf-8")).get("name")
            except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
                warnings.append(f"{_display(path, repo_root)}: 読めない TOML なので name の重なりを確かめられません ({exc})")
                continue
            if isinstance(other_name, str) and other_name in wanted_names:
                conflicts.append(
                    f"{_display(path, repo_root)}: name {other_name!r} が {wanted_names[other_name]} と重なります"
                )
    return {"rows": rows, "stale": stale, "conflicts": conflicts, "warnings": warnings}


# ─────────────────── apply ───────────────────
def _atomic_write(path: Path, text: str) -> None:
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def apply_changes(writes: list[tuple[Path, str]], removes: list[Path]) -> None:
    """全部書くか、失敗したら書く前の中身へ戻す。"""
    touched = [path for path, _ in writes] + removes
    preimages = [(path, path.read_bytes() if path.is_file() else None) for path in touched]
    try:
        for path, text in writes:
            _atomic_write(path, text)
            if path.read_text(encoding="utf-8") != text:
                raise OSError(f"書いた後の読み戻しが一致しません: {path}")
        for path in removes:
            path.unlink()
    except BaseException as original:
        failures = []
        for path, content in reversed(preimages):
            try:
                if content is None:
                    path.unlink(missing_ok=True)
                else:
                    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(content)
                    os.replace(temporary, path)
            except BaseException as rollback_error:  # noqa: BLE001 - 全件の戻しを試みる
                failures.append(f"{path}: {rollback_error}")
        detail = f"; 戻せなかったもの: {'; '.join(failures)}" if failures else "; 書く前の状態へ戻しました"
        raise ContractError(f"書き込みに失敗しました ({original}){detail}") from original


# ─────────────────── run ───────────────────
def run(repo_root: Path, plugin: str, target_dir: Path, mode: str) -> tuple[dict, int]:
    plan = build_plan(repo_root, plugin, target_dir)
    rows, stale, conflicts = plan["rows"], plan["stale"], plan["conflicts"]
    changes = [row for row in rows if row["state"] in {"missing", "outdated"}]
    paths = [row["file"] for row in changes] + [_display(path, repo_root) for path in stale]
    report: dict = {
        "schema_version": SCHEMA_VERSION,
        "mode": mode,
        "plugin": plugin,
        "target_dir": _display(target_dir, repo_root),
        "agents": [{k: v for k, v in row.items() if not k.startswith("_")} for row in rows],
        "stale": [_display(path, repo_root) for path in stale],
        "conflicts": conflicts,
        "warnings": plan["warnings"],
        "changed": len(paths),
        "paths": paths,
    }
    if conflicts:
        report["status"] = "conflict"
        return report, EXIT_CONFLICT
    if mode == "dry-run":
        diff: list[str] = []
        for row in changes:
            path = row["_path"]
            before = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True) if path.is_file() else []
            diff.extend(difflib.unified_diff(before, row["_text"].splitlines(keepends=True), row["file"], row["file"]))
        for path in stale:
            before = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
            shown = _display(path, repo_root)
            diff.extend(difflib.unified_diff(before, [], shown, "/dev/null"))
        report["diff"] = "".join(diff)
    if mode == "apply":
        if paths:
            target_dir.mkdir(parents=True, exist_ok=True)
            apply_changes([(row["_path"], row["_text"]) for row in changes], stale)
        report["status"] = "synced" if paths else "noop"
        return report, EXIT_OK
    report["status"] = "drift" if paths else "noop"
    return report, EXIT_DRIFT if paths else EXIT_OK


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo-root", default=".")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--plugin", default=DEFAULT_PLUGIN)
    scope.add_argument("--all", action="store_true", help="agents/*.md を持つ全 plugin を順に扱う")
    parser.add_argument("--target-dir", help="既定 <repo-root>/.codex/agents")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_const", const="apply", dest="mode")
    modes.add_argument("--check", action="store_const", const="check", dest="mode")
    modes.add_argument("--dry-run", action="store_const", const="dry-run", dest="mode")
    parser.set_defaults(mode="check")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", args.plugin):
        parser.error(f"--plugin は plugin の dir 名です: {args.plugin!r}")
    return args


def plugins_with_agents(repo_root: Path) -> list[str]:
    """agents/*.md を 1 本以上持つ plugin の dir 名 (名前順)。"""
    root = repo_root / "plugins"
    return sorted(path.name for path in root.iterdir()
                  if path.is_dir() and any((path / "agents").glob("*.md"))) if root.is_dir() else []


def _run_one(repo_root: Path, plugin: str, target_dir: Path, mode: str) -> tuple[dict, int]:
    try:
        return run(repo_root, plugin, target_dir, mode)
    except ContractError as exc:
        return {"schema_version": SCHEMA_VERSION, "plugin": plugin, "status": "invalid", "error": str(exc)}, EXIT_INVALID


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    target_dir = Path(args.target_dir).absolute() if args.target_dir else repo_root / ".codex" / "agents"
    plugins = plugins_with_agents(repo_root) if args.all else [args.plugin]
    results = [_run_one(repo_root, plugin, target_dir, args.mode) for plugin in plugins]
    code = max((result[1] for result in results), default=EXIT_OK)
    if args.json:
        if args.all:
            statuses = [report["status"] for report, _ in results]
            worst = next((state for state in ("invalid", "conflict", "drift", "synced") if state in statuses), "noop")
            print(json.dumps({"schema_version": SCHEMA_VERSION, "mode": args.mode, "status": worst,
                              "plugins": [report for report, _ in results]}, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(results[0][0], ensure_ascii=False, indent=2))
        return code
    for report, _ in results:
        _print_summary(report)
    return code


def _print_summary(report: dict) -> None:
    if report["status"] == "invalid":
        print(f"codex-agents: status=invalid plugin={report.get('plugin', '')} error={report['error']}")
    else:
        counts = {state: sum(1 for row in report["agents"] if row["state"] == state)
                  for state in ("installed", "outdated", "missing", "conflict")}
        print(
            f"codex-agents: status={report['status']} plugin={report['plugin']} "
            f"target={report['target_dir']} agents={len(report['agents'])} "
            + " ".join(f"{k}={v}" for k, v in counts.items())
            + f" stale={len(report['stale'])}"
        )
        for line in report["conflicts"]:
            print(f"conflict: {line}", file=sys.stderr)
        for line in report["warnings"]:
            print(f"warning: {line}", file=sys.stderr)
        if report.get("diff"):
            sys.stdout.write(report["diff"])


if __name__ == "__main__":
    raise SystemExit(main())
