#!/usr/bin/env python3
# /// script
# name: extract-capability-dependency-graph
# purpose: 生成された harness 内の skill / slash-command / sub-agent / hook / script surface を走査し、frontmatter refs・明示参照から capability 依存グラフを決定論的に抽出する。checklist item depends_on だけでなく cross-surface の『どの capability がどの capability/asset を使うか』を knowledge 化できる入力にする (H6 の横断依存 graph 抽出物)。
# inputs:
#   - argv: <plugin_root_or_generated_harness_dir> (生成先 harness の skills/ commands/ agents/ hooks/ scripts/ を read-only 走査)
# outputs:
#   - stdout: {"nodes":[{id,kind,path}],"edges":[{from,to,type,source_ref}],"gaps":[...]} JSON (node/edge は id 昇順で正準化)
#   - stderr: fail-closed 診断 (空 graph / 循環 / 未知参照)
#   - exit: 0=OK / 1=fail-closed (空 graph・循環・未知参照) / 2=usage/IO error
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""生成 harness の cross-surface 依存グラフを決定論抽出する (C06)。

with-goal-seek の engine:task-graph 変種が、生成済み harness の surface 間依存を knowledge 化
するための入力を作る。checklist の実行順序状態 (progress.json = 唯一の truth) とは別レイヤの
**派生情報** (どの surface がどの capability/asset に依存するか) であり、別状態ファイルを
新設しない (H6・単一truth原則と非矛盾)。

node = 第一級 surface (skill/command/agent/hook/script)。id は `<kind>:<name>` で衝突回避。
edge = ある surface 定義内から別の**発見済み** surface を参照する明示リンク。
gaps = 第一級 surface の呼出形 (Skill(x)/Agent(x)/scripts/x.py 等) だが x が未発見 & builtin
        allowlist 外の参照 (dangling)。

fail-closed (exit1): node 空 / edge 循環 / gaps 非空 (常に最も厳格な依存整合検査)。
JSON は失敗時も stdout へ出す (C07/C08 が graph+gaps を読めるようにするため)。

Exit 0 = OK, 1 = fail-closed, 2 = usage/IO error。
"""
from __future__ import annotations

import argparse
import ast
import json
import posixpath
import re
import shlex
import sys
from datetime import date, datetime, timezone
from pathlib import Path

# builtin (第一党でない) 参照先。gap 誤検出を避けるため edge/gap どちらにもしない。
BUILTIN_AGENTS = frozenset({"general-purpose", "explore", "plan", "claude", "statusline-setup"})

_SKILL_INVOKE_RE = re.compile(r"Skill\(\s*([a-z0-9][a-z0-9-]*)\s*\)")
_AGENT_INVOKE_RE = re.compile(r"Agent\(\s*([a-z0-9][a-z0-9-]*)\s*\)")
_FM_PAIR_RE = re.compile(r"^\s*pair:\s*([a-z0-9][a-z0-9-]*)\s*$", re.MULTILINE)
_FM_AGENT_RE = re.compile(r"^\s*(?:agent|subagent_type):\s*([a-z0-9][a-z0-9-]*)\s*$", re.MULTILINE)
_SCRIPT_REF_RE = re.compile(r"scripts/([A-Za-z0-9_][A-Za-z0-9_.-]*\.py)")
_FM_NAME_RE = re.compile(r"^\s*name:\s*([A-Za-z0-9][A-Za-z0-9_-]*)\s*$", re.MULTILINE)

_ID_NUM_TAIL_RE = re.compile(r"(\d+)$")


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


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _without_python_docstrings(path: Path, text: str) -> str:
    """Python の説明文字列を呼出しとして誤認しない。

    依存抽出器自身の docstring にある `Skill(x)` などは例示であり、
    runtime edge ではない。実行可能な Python だけ AST で docstring 行を除外し、
    壊れた合成 fixture は従来どおり raw text で fail-closed 検査する。
    """
    if path.suffix != ".py":
        return text
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text
    hidden: set[int] = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not body or not isinstance(body, list):
            continue
        first = body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
            hidden.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
    return "\n".join(
        "" if lineno in hidden else line
        for lineno, line in enumerate(text.splitlines(), start=1)
    )


def _external_script(root: Path, name: str, context: str) -> Path | None:
    """workspace 内の明示的な cross-plugin/repo script 参照を解決する。"""
    if root.parent.name != "plugins":
        return None
    repo = root.parent.parent
    candidates = set(repo.glob(f"scripts/{name}"))
    candidates.update(root.parent.glob(f"*/scripts/{name}"))
    candidates.update(root.parent.glob(f"*/skills/*/scripts/{name}"))
    candidates = {path.resolve() for path in candidates if path.is_file() and root.resolve() not in path.resolve().parents}
    if not candidates:
        return None

    normalized = context.replace("plugin:", "plugins/")
    explicit: list[Path] = []
    for candidate in candidates:
        rel = candidate.relative_to(repo.resolve()).as_posix()
        parts = rel.split("/")
        plugin_rel = "/".join(parts[1:]) if parts[0] == "plugins" else rel
        if rel in normalized or plugin_rel in normalized:
            explicit.append(candidate)
    if len(explicit) == 1:
        return explicit[0]
    if len(candidates) == 1:
        return next(iter(candidates))
    return None


def _surface_name(path: Path, text: str, fallback: str) -> str:
    m = _FM_NAME_RE.search(text)
    return m.group(1) if m else fallback


def discover_nodes(root: Path) -> list[dict]:
    """skills/commands/agents/hooks/scripts を走査し node 一覧を返す (path でソート)。"""
    nodes: list[dict] = []

    for skill_md in sorted(root.glob("skills/*/SKILL.md")):
        text = _read(skill_md)
        name = _surface_name(skill_md, text, skill_md.parent.name)
        nodes.append({"id": f"skill:{name}", "kind": "skill", "path": str(skill_md.relative_to(root))})

    for cmd in sorted(root.glob("commands/*.md")):
        text = _read(cmd)
        name = _surface_name(cmd, text, cmd.stem)
        nodes.append({"id": f"command:{name}", "kind": "command", "path": str(cmd.relative_to(root))})

    for agent in sorted(root.glob("agents/*.md")):
        text = _read(agent)
        name = _surface_name(agent, text, agent.stem)
        nodes.append({"id": f"agent:{name}", "kind": "agent", "path": str(agent.relative_to(root))})

    for hook in sorted(root.glob("hooks/*")):
        if hook.is_file() and not is_retired_hook(hook, root):
            nodes.append({"id": f"hook:{hook.name}", "kind": "hook", "path": str(hook.relative_to(root))})

    # scripts は plugin-root と各 skill 配下の両方を対象 (id は basename で衝突回避)。
    for script in sorted(set(root.glob("scripts/*.py")) | set(root.glob("skills/*/scripts/*.py"))):
        nodes.append({"id": f"script:{script.name}", "kind": "script", "path": str(script.relative_to(root))})

    # id 昇順で正準化 (kind, name の辞書順)。
    nodes.sort(key=lambda n: n["id"])
    return nodes


def _resolve(kind: str, name: str, node_ids: set[str]) -> str | None:
    cand = f"{kind}:{name}"
    return cand if cand in node_ids else None


def extract_edges(root: Path, nodes: list[dict]) -> tuple[list[dict], list[dict]]:
    """各 node 定義から発見済み surface への edge を抽出し、未解決を gaps に分離する。"""
    node_ids = {n["id"] for n in nodes}
    edges: list[dict] = []
    gaps: list[dict] = []
    seen_edges: set[tuple[str, str, str]] = set()
    external_nodes: dict[str, dict] = {}

    def add(src: str, kind: str, name: str, etype: str, ref: str, context: str = "") -> None:
        if kind == "agent" and name in BUILTIN_AGENTS:
            return
        target = _resolve(kind, name, node_ids)
        if target is None and kind == "script":
            external = _external_script(root, name, context)
            if external is not None:
                repo = root.parent.parent.resolve()
                rel = external.relative_to(repo).as_posix()
                target = f"external-script:{rel}"
                external_nodes[target] = {
                    "id": target,
                    "kind": "external-script",
                    "path": rel,
                }
        if target is None:
            gap_key = (src, f"{kind}:{name}", etype)
            if gap_key not in seen_edges:
                seen_edges.add(gap_key)
                gaps.append({"from": src, "ref": f"{kind}:{name}", "type": etype, "source_ref": ref})
            return
        key = (src, target, etype)
        if key not in seen_edges:
            seen_edges.add(key)
            edges.append({"from": src, "to": target, "type": etype, "source_ref": ref})

    for node in nodes:
        path = root / node["path"]
        text = _without_python_docstrings(path, _read(path))
        src = node["id"]
        ref = node["path"]
        for m in _SKILL_INVOKE_RE.finditer(text):
            add(src, "skill", m.group(1), "skill-invoke", ref)
        for m in _AGENT_INVOKE_RE.finditer(text):
            add(src, "agent", m.group(1), "agent-invoke", ref)
        for m in _FM_PAIR_RE.finditer(text):
            add(src, "skill", m.group(1), "pair", ref)
        for m in _FM_AGENT_RE.finditer(text):
            add(src, "agent", m.group(1), "agent-bind", ref)
        for m in _SCRIPT_REF_RE.finditer(text):
            line_start = text.rfind("\n", 0, m.start()) + 1
            line_end = text.find("\n", m.end())
            context = text[line_start:] if line_end < 0 else text[line_start:line_end]
            add(src, "script", m.group(1), "script-call", ref, context)

    nodes.extend(external_nodes.values())
    nodes.sort(key=lambda n: n["id"])
    edges.sort(key=lambda e: (e["from"], e["to"], e["type"]))
    gaps.sort(key=lambda g: (g["from"], g["ref"], g["type"]))
    return edges, gaps


def find_cycle(nodes: list[dict], edges: list[dict]) -> list[str] | None:
    """edge (from->to) の依存グラフに循環があれば 1 例のパスを返す (反復 DFS)。

    明示スタックの 3-color DFS + path 追跡で、数百 surface の深い直鎖でも Python 再帰上限に
    触れない (再帰実装は深鎖で RecursionError=crash になり fail-closed でないため反復化する)。
    """
    adjacency: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    for e in edges:
        adjacency.setdefault(e["from"], []).append(e["to"])
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {node: WHITE for node in adjacency}

    for start in adjacency:
        if color[start] != WHITE:
            continue
        color[start] = GRAY
        stack: list[tuple[str, object]] = [(start, iter(adjacency.get(start, [])))]
        path: list[str] = [start]
        while stack:
            node, it = stack[-1]
            nxt = None
            for cand in it:  # type: ignore[assignment]
                if cand not in color or color[cand] == BLACK:
                    continue
                nxt = cand
                break
            if nxt is None:
                color[node] = BLACK
                stack.pop()
                path.pop()
            elif color[nxt] == GRAY:
                return path[path.index(nxt):] + [nxt]
            else:  # WHITE
                color[nxt] = GRAY
                stack.append((nxt, iter(adjacency.get(nxt, []))))
                path.append(nxt)
    return None


def build_graph(root: Path) -> tuple[dict, list[str]]:
    """(graph, findings) を返す。findings 非空 = fail-closed 条件成立。"""
    nodes = discover_nodes(root)
    edges, gaps = extract_edges(root, nodes)
    graph = {"nodes": nodes, "edges": edges, "gaps": gaps}
    findings: list[str] = []
    if not nodes:
        findings.append("空 graph: surface node が 1 件も発見されない (走査対象が harness ディレクトリか確認)")
    cycle = find_cycle(nodes, edges)
    if cycle:
        findings.append("循環依存: " + " -> ".join(cycle))
    if gaps:
        findings.append(
            f"未知参照 (dangling) {len(gaps)} 件: "
            + ", ".join(f"{g['from']}→{g['ref']}" for g in gaps[:5])
            + (" ..." if len(gaps) > 5 else "")
        )
    return graph, findings


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("harness_dir", help="生成先 harness ディレクトリ (plugin root 相当)")
    try:
        args = p.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    root = Path(args.harness_dir)
    if not root.is_dir():
        sys.stderr.write(f"harness ディレクトリが存在しない: {root}\n")
        return 2

    graph, findings = build_graph(root)
    # JSON は失敗時も stdout へ (C07/C08 が graph+gaps を読めるように)。
    sys.stdout.write(json.dumps(graph, ensure_ascii=False, indent=2) + "\n")
    if findings:
        for f in findings:
            sys.stderr.write(f"fail-closed: {f}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
