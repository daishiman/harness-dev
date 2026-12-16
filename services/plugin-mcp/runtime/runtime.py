#!/usr/bin/env python3
"""runtime pack の部品 (依存・hook・subagent) を、手元の project に入れる (stdlib だけ)。

この file は build-bundles が runtime pack の `_plugin-mcp/runtime.py` に入れる。
読むのは pack の根 (この file の 2 つ上) の `_plugin-mcp/manifest.json` だけ (hooks.json や agents/ を読み直さない)。
manifest は build が正規化したもので、形は scripts/mcp-route.ts の RuntimePackManifest。

使い方 (CLIENT は claude か codex。既定は claude):
  python3 _plugin-mcp/runtime.py status                       [--client CLIENT] [--project DIR]
  python3 _plugin-mcp/runtime.py setup  print|status|run
  python3 _plugin-mcp/runtime.py hooks  print|status|install|uninstall  [--client CLIENT] [--project DIR] [--settings PATH]
  python3 _plugin-mcp/runtime.py agents print|status|install|uninstall  [--client CLIENT] [--project DIR]

- 書き先は project の中だけ (~/.claude と ~/.codex には書かない)。
    hook:     claude は <project>/.claude/settings.local.json、codex は <project>/.codex/hooks.json
    subagent: claude は <project>/.claude/agents/<name>.md、codex は <project>/.codex/agents/<name>.toml
  project は --project、無ければ claude は環境変数 CLAUDE_PROJECT_DIR か今の dir、codex は今の dir から上の git の根か今の dir。
  この約束の守りは「書き先の守り」の節 (write_scope_problem) の 1 か所にある。install と uninstall は、次のときに何も書かずに
  exit 1 で止める: project が home そのもの、書き先 (symlink の先を含む) が project の外 (--settings を含む)、書き先が利用者全体の
  設定の dir (~/.claude・~/.codex・CLAUDE_CONFIG_DIR・CODEX_HOME) の中。print と status は止めずに注意の 1 行を出す。
- hook の書き先の file は、ほかの設定と hook を残したまま、この plugin の印 (PLUGIN_MCP_HOOK) の付いた hook だけを入れ替える。
  JSON として読めなければ何も書かずに exit 2 で止める (手で書いた設定を壊さない)。
- subagent の file は、この plugin の印 (PLUGIN_MCP_AGENT) の付いたものだけを書き換え・消す。
  同じ名前の file が印なしで (または別の plugin の印で) あれば、何も書かずに exit 3 で止める (上書きしない)。
- 何度実行しても同じ結果になる。版を上げたときも同じ手順 (前の版のものを外してから入れる)。
- status は、入っていて最新なら (または入れるものが無ければ) exit 0、入っていないか古ければ exit 4。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

PACK_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META_DIR = "_plugin-mcp"
MANIFEST_SCHEMA = 1

# 名前の規則 (scripts/mcp-route.ts の nameError と同じ。scripts/mcp-route-cases.json の names の表で試験する)。
# Python の $ は末尾の改行の前でも当たるので、fullmatch で全体を見る。
# 長さ (NAME_MAX) は文字の検査と分けて見る。表のとおり、長すぎる名前には「英小文字・数字・-」ではなく
# 「64 字までにしてください」を返すため。上限は src/api/slug.ts の SLUG_PATTERN ({0,63}) と同じ 64 字。
NAME_PATTERN = r"[a-z0-9][a-z0-9-]*"
NAME_RE = re.compile(NAME_PATTERN)
NAME_MAX = 64
RESERVED_SKILL_NAMES = ("_plugin", "_agents", "_commands")
NAME_LABEL = {
    "plugin": "plugin の slug (フォルダ名)",
    "skill": "skill の id (フォルダ名)",
    "agent": "agent の名前 (ファイル名)",
    "command": "command の名前 (ファイル名)",
}
EVENT_RE = re.compile(r"[A-Za-z]+")
ENV_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

HOOK_MARK = "PLUGIN_MCP_HOOK"
AGENT_MARK = "PLUGIN_MCP_AGENT"
CLIENTS = ("claude", "codex")
CLIENT_LABEL = {"claude": "Claude Code", "codex": "Codex"}
# hook の command の頭で、pack の dir を指すように export する変数 (CLAUDE_PLUGIN_ROOT と PLUGIN_ROOT は常に)。
ROOT_ENV = ("CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT")
# 手元で値を用意できる変数。これ以外の CLAUDE_* を hook が使うと、Codex では空になる (status で知らせる)。
PROVIDED_ENV = {"CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT", "PLUGIN_DIR", "CLAUDE_SKILL_DIR", "CLAUDE_PROJECT_DIR"}
SKILL_REF_RE = re.compile(r"(?:CLAUDE_PLUGIN_ROOT|PLUGIN_ROOT|PLUGIN_DIR)\}*/skills/(" + NAME_PATTERN + r")/")
SETUP_DONE = "setup-ok.json"

EXIT_OK = 0
EXIT_STOP = 1
EXIT_UNREADABLE = 2
EXIT_CONFLICT = 3
EXIT_NOT_READY = 4

# 利用者に見せる文のうち、MCP の応答と画面にも出るもの。正本は src/mcp/prep-text.ts の PREP_TEXT で、ここは写し
# (この file は TS を読めない)。値と、わざと違えた所とその理由は test/runtime/runtime-py-text.test.ts の表で照らす。
CODEX_TRUST_NOTE = (
    "Codex は、入れた hook を /hooks で中身を確かめて信頼 (trust) するまで動かしません。"
    "project の .codex/ を読むには、その project を trusted にしておく必要もあります。"
)
CLAUDE_HOOKS_NOTE = "入れた後は Claude Code を開き直すか /hooks で確かめると効き始めます。"
DECLINED_NOTE = "利用者が断った項目は、この会話では尋ね直しません。"
UNREACHABLE_REASON = {
    "event": "Codex にこの event がありません",
    "field": "Codex に無い欄を使います",
    "tool": "Codex に無い tool です",
}


class Stop(Exception):
    """利用者に理由を見せて止める。code は終了コード。"""

    def __init__(self, message: str, code: int = EXIT_STOP) -> None:
        super().__init__(message)
        self.code = code


def name_error(kind: str, name: str) -> str | None:
    """名前が規則に合わなければ、直し方を言う文を返す。合えば None。"""
    label = NAME_LABEL[kind]
    if kind == "skill" and name in RESERVED_SKILL_NAMES:
        return f"{label} {name} は予約済みです ({'・'.join(RESERVED_SKILL_NAMES)} は束の名前に使います)"
    if not NAME_RE.fullmatch(name):
        return f"{label} {name} は英小文字・数字・- にしてください (先頭は英小文字か数字)"
    if len(name) > NAME_MAX:
        return f"{label} {name} は {NAME_MAX} 字までにしてください"
    return None


def sh_quote(value: str) -> str:
    """sh の単一引用符で囲む ( ' は '\\'' にする)。src/mcp/local.ts の shQuote と同じ規則。"""
    return "'" + value.replace("'", "'\\''") + "'"


def read_json(path: str, what: str) -> object:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise Stop(f"{what} がありません: {path}") from None
    except (OSError, ValueError) as e:
        raise Stop(f"{what} を JSON として読めません: {path} ({e})", EXIT_UNREADABLE) from None


# ---- manifest ----


def safe_rel(value: object, what: str) -> str:
    """pack の根からの相対 path (根の外へ出ない)。"""
    if not isinstance(value, str) or value == "" or value.startswith("/") or "\\" in value:
        raise Stop(f"manifest.json の {what} が pack の中の相対 path ではありません: {value!r}")
    parts = [p for p in value.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise Stop(f"manifest.json の {what} が pack の外を指します: {value!r}")
    return "/".join(parts) or "."


def check_hook_settings(value: object, what: str) -> dict:
    if not isinstance(value, dict):
        raise Stop(f"manifest.json の {what} が object ではありません")
    for event, groups in value.items():
        if not isinstance(event, str) or not EVENT_RE.fullmatch(event):
            raise Stop(f"manifest.json の {what} の event 名 {event!r} が不正です")
        if not isinstance(groups, list):
            raise Stop(f"manifest.json の {what}.{event} が配列ではありません")
        for g in groups:
            if not isinstance(g, dict) or not isinstance(g.get("hooks"), list) or not g["hooks"]:
                raise Stop(f"manifest.json の {what}.{event} の組に hooks の配列がありません")
            if "matcher" in g and not isinstance(g["matcher"], str):
                raise Stop(f"manifest.json の {what}.{event} の matcher が文字列ではありません")
            for h in g["hooks"]:
                if not isinstance(h, dict) or h.get("type") != "command":
                    raise Stop(f"manifest.json の {what}.{event} に command ではない hook があります")
                if not isinstance(h.get("command"), str) or not h["command"].strip():
                    raise Stop(f"manifest.json の {what}.{event} に空の command があります")
    return value


def load_manifest() -> dict:
    m = read_json(os.path.join(PACK_ROOT, META_DIR, "manifest.json"), "manifest.json")
    if not isinstance(m, dict):
        raise Stop("manifest.json の最上位が object ではありません")
    if m.get("schema") != MANIFEST_SCHEMA:
        raise Stop(
            f"manifest.json の schema が {m.get('schema')!r} です。この runtime.py は {MANIFEST_SCHEMA} だけを読みます"
            " (prepare_runtime で新しい pack を用意してください)"
        )
    slug = m.get("slug")
    if not isinstance(slug, str):
        raise Stop("manifest.json に slug がありません")
    err = name_error("plugin", slug)
    if err:
        raise Stop(f"manifest.json の {err}")
    if not isinstance(m.get("version"), str):
        raise Stop("manifest.json に version がありません")
    hooks = m.get("hooks")
    if not isinstance(hooks, dict):
        raise Stop("manifest.json の hooks が object ではありません")
    for client in CLIENTS:
        check_hook_settings(hooks.get(client), f"hooks.{client}")
    unreachable = hooks.get("codexUnreachable")
    if not isinstance(unreachable, list) or not all(isinstance(u, dict) for u in unreachable):
        raise Stop("manifest.json の hooks.codexUnreachable が配列ではありません")
    env = m.get("hookEnv")
    if not isinstance(env, list) or not all(isinstance(e, str) and ENV_NAME_RE.fullmatch(e) for e in env):
        raise Stop("manifest.json の hookEnv が変数名の配列ではありません")
    agents = m.get("agents")
    if not isinstance(agents, list):
        raise Stop("manifest.json の agents が配列ではありません")
    for a in agents:
        if not isinstance(a, dict) or not isinstance(a.get("name"), str):
            raise Stop("manifest.json の agents に name の無い項目があります")
        err = name_error("agent", a["name"])
        if err:
            raise Stop(f"manifest.json の {err}")
        for key in ("description", "tools", "model"):
            if not isinstance(a.get(key), str):
                raise Stop(f"manifest.json の agent {a['name']} の {key} が文字列ではありません")
        a["path"] = safe_rel(a.get("path"), f"agent {a['name']} の path")
        if not a["path"].endswith(".md"):
            raise Stop(f"manifest.json の agent {a['name']} の path が .md ではありません")
        if "skill" in a:
            err = name_error("skill", a["skill"]) if isinstance(a["skill"], str) else "skill が文字列ではありません"
            if err:
                raise Stop(f"manifest.json の agent {a['name']} の {err}")
    if len({a["name"] for a in agents}) != len(agents):
        raise Stop("manifest.json の agents に同じ名前が 2 つあります")
    setup = m.get("setup")
    if not isinstance(setup, list):
        raise Stop("manifest.json の setup が配列ではありません")
    for s in setup:
        if not isinstance(s, dict) or not isinstance(s.get("run"), str) or not s["run"].strip():
            raise Stop("manifest.json の setup に run の無い項目があります")
        if not isinstance(s.get("needs"), str):
            raise Stop("manifest.json の setup の needs が文字列ではありません")
        s["cwd"] = safe_rel(s.get("cwd"), "setup の cwd")
        skipped = s.get("skippedScripts")
        if not isinstance(skipped, list) or not all(isinstance(x, str) for x in skipped):
            raise Stop("manifest.json の setup の skippedScripts が文字列の配列ではありません")
    return m


# ---- project と client ----


def project_dir(args: argparse.Namespace) -> str:
    if args.project:
        return os.path.abspath(args.project)
    if args.client == "claude":
        return os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    # Codex は project の .codex/ を repo の根で読むので、今の dir から上の git の根を探す。
    here = os.path.abspath(os.getcwd())
    probe = here
    while True:
        if os.path.exists(os.path.join(probe, ".git")):
            return probe
        parent = os.path.dirname(probe)
        if parent == probe:
            return here
        probe = parent


def atomic_write(path: str, text: str) -> None:
    real = os.path.realpath(path)
    os.makedirs(os.path.dirname(real), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".plugin-mcp-", suffix=".tmp", dir=os.path.dirname(real))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, real)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


# ---- 書き先の守り ----
# docstring の「書き先は project の中だけ (~/.claude と ~/.codex には書かない)」を守る所はここだけ。
# install と uninstall は、書く・消す前に必ず guard_writes を通す。print と status は読むだけなので止めず、
# scope_note の注意を 1 行出す。どれも write_scope_problem の判定を使う。
# 比べるのは realpath どうし。atomic_write は realpath に書くので、symlink で外へ出る書き先もここで止まる。

SCOPE_NEXT_STEP = "project の dir に cd してから動かすか、--project <dir> を渡してください"


def home_dir() -> str:
    return os.path.realpath(os.path.expanduser("~"))


def user_config_dirs() -> list[str]:
    """利用者全体の設定の dir (realpath)。Claude Code の CLAUDE_CONFIG_DIR と Codex の CODEX_HOME があれば、それも入れる。"""
    home = os.path.expanduser("~")
    dirs = [os.path.join(home, ".claude"), os.path.join(home, ".codex")]
    dirs += [os.path.expanduser(v) for v in (os.environ.get("CLAUDE_CONFIG_DIR"), os.environ.get("CODEX_HOME")) if v]
    return [os.path.realpath(d) for d in dirs]


def within(path: str, root: str) -> bool:
    return os.path.commonpath([path, root]) == root


def write_scope_problem(project: str, path: str) -> tuple[str, str] | None:
    """path に書く (消す) と project の外か利用者全体の設定に及ぶなら (何が起きたか, 次の手)。及ばなければ None。"""
    real_project = os.path.realpath(project)
    real = os.path.realpath(path)
    shown = path if real == os.path.abspath(path) else f"{path} (実体は {real})"
    if real_project == home_dir():
        return (
            f"project が home の dir ({real_project}) になっています。ここに書くと、利用者全体の設定 (~/.claude・~/.codex) を変えてしまいます",
            SCOPE_NEXT_STEP,
        )
    for d in user_config_dirs():
        if within(real, d):
            return (f"書き先 {shown} が、利用者全体の設定の dir ({d}) の中です", SCOPE_NEXT_STEP)
    if not within(real, real_project):
        return (
            f"書き先 {shown} が project ({real_project}) の外です",
            "--settings には project の中の file を渡し、書き先の dir や file が symlink で project の外を指していないか確かめてください",
        )
    return None


def guard_writes(project: str, paths: list[str], action: str) -> None:
    """paths のどれかが project の外に及ぶなら、何も書かずに止める (install と uninstall の入口で呼ぶ)。"""
    for p in paths:
        problem = write_scope_problem(project, p)
        if problem:
            what, step = problem
            raise Stop(f"{what}。{action} は何も書かずに止めました。{step}。")


def scope_note(project: str, paths: list[str]) -> str | None:
    """print と status で出す注意の 1 行。install と uninstall が止まる状態でなければ None。"""
    for p in paths:
        problem = write_scope_problem(project, p)
        if problem:
            what, step = problem
            return f"注意: {what}。ここでは install と uninstall は止まります。{step}。"
    return None


# ---- hook ----


def hook_marker(slug: str) -> str:
    return f"{HOOK_MARK}={sh_quote(slug)}"


def skill_of(command: str) -> str | None:
    """command が pack の skills/<id>/ の下を 1 つだけ指すなら、その id (CLAUDE_SKILL_DIR に渡す)。"""
    ids = set(SKILL_REF_RE.findall(command))
    if len(ids) != 1:
        return None
    skill = ids.pop()
    return skill if os.path.isdir(os.path.join(PACK_ROOT, "skills", skill)) else None


def wrap_command(command: str, m: dict, client: str, project: str) -> str:
    """command の頭に、pack の場所を渡す 1 行を付ける。pack の dir が消えていたら、その hook は何もせずに終わる。"""
    root = sh_quote(PACK_ROOT)
    env = [f"{name}={root}" for name in ROOT_ENV]
    if "PLUGIN_DIR" in m["hookEnv"]:
        env.append(f"PLUGIN_DIR={root}")
    skill = skill_of(command)
    if skill:
        env.append(f"CLAUDE_SKILL_DIR={sh_quote(os.path.join(PACK_ROOT, 'skills', skill))}")
    if client == "codex":
        # Codex は hook に CLAUDE_PROJECT_DIR を渡さないので、入れた project の根を渡す。
        env.append(f"CLAUDE_PROJECT_DIR={sh_quote(project)}")
    env.append(hook_marker(m["slug"]))
    return f"test -d {root} || exit 0; export {' '.join(env)}; {command}"


def pack_groups(m: dict, client: str, project: str) -> dict[str, list[dict]]:
    """manifest の hook を、書き先に足す形 (command を包んだもの) にする。"""
    out: dict[str, list[dict]] = {}
    for event, groups in m["hooks"][client].items():
        for g in groups:
            new_group: dict = {}
            if "matcher" in g:
                new_group["matcher"] = g["matcher"]
            new_group["hooks"] = [{**h, "command": wrap_command(h["command"], m, client, project)} for h in g["hooks"]]
            out.setdefault(event, []).append(new_group)
    return out


def hooks_target(args: argparse.Namespace, project: str) -> str:
    if args.settings:
        return os.path.abspath(args.settings)
    if args.client == "codex":
        return os.path.join(project, ".codex", "hooks.json")
    return os.path.join(project, ".claude", "settings.local.json")


def load_settings(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    data = read_json(path, "書き先の file")
    if not isinstance(data, dict):
        raise Stop(f"書き先の file の最上位が object ではありません: {path}", EXIT_UNREADABLE)
    if "hooks" in data and not isinstance(data["hooks"], dict):
        raise Stop(f"書き先の file の hooks が object ではありません: {path}", EXIT_UNREADABLE)
    return data


def is_ours(h: object, slug: str) -> bool:
    return isinstance(h, dict) and hook_marker(slug) in str(h.get("command", ""))


def without_slug(settings: dict, slug: str) -> tuple[dict, int]:
    """slug の印が付いた hook を外す。空になった組と event も外す。外した数も返す。"""
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return settings, 0
    removed = 0
    kept_events: dict = {}
    for event, groups in hooks.items():
        if not isinstance(groups, list):
            kept_events[event] = groups
            continue
        kept_groups = []
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                kept_groups.append(group)
                continue
            items = [h for h in group["hooks"] if not is_ours(h, slug)]
            removed += len(group["hooks"]) - len(items)
            if items:
                kept_groups.append({**group, "hooks": items})
        if kept_groups:
            kept_events[event] = kept_groups
    out = dict(settings)
    if kept_events:
        out["hooks"] = kept_events
    else:
        out.pop("hooks", None)
    return out, removed


def ours_only(settings: dict, slug: str) -> dict[str, list[dict]]:
    """書き先から、slug の印が付いた hook だけを、組の形のまま抜き出す (status で manifest と比べる)。"""
    out: dict[str, list[dict]] = {}
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return out
    for event, groups in hooks.items():
        if not isinstance(groups, list):
            continue
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                continue
            items = [h for h in group["hooks"] if is_ours(h, slug)]
            if items:
                new_group = {k: v for k, v in group.items() if k == "matcher"}
                new_group["hooks"] = items
                out.setdefault(event, []).append(new_group)
    return out


def with_groups(settings: dict, groups: dict[str, list[dict]]) -> dict:
    out = dict(settings)
    hooks = dict(out.get("hooks") or {})
    for event, items in groups.items():
        hooks[event] = list(hooks.get(event) or []) + items
    if hooks:
        out["hooks"] = hooks
    return out


def write_settings(path: str, data: dict) -> None:
    atomic_write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def count(groups: dict[str, list[dict]]) -> int:
    return sum(len(g["hooks"]) for gs in groups.values() for g in gs)


def canonical(groups: dict[str, list[dict]]) -> list[str]:
    """組の並びに左右されずに比べる形 (event・matcher・hook の 1 件ずつ)。"""
    return sorted(
        json.dumps([event, g.get("matcher"), h], ensure_ascii=False, sort_keys=True)
        for event, gs in groups.items()
        for g in gs
        for h in g["hooks"]
    )


def codex_notes(m: dict) -> list[str]:
    """Codex で動かない hook と、値の無い変数を利用者に見せる行。"""
    lines = [CODEX_TRUST_NOTE]
    unreachable = m["hooks"]["codexUnreachable"]
    if unreachable:
        lines.append(f"Codex で動かない hook ({len(unreachable)} 件。Claude Code では動きます):")
        for u in unreachable:
            what = ", ".join(u.get("tools") or u.get("fields") or [])
            reason = UNREACHABLE_REASON.get(str(u.get("reason")), str(u.get("reason")))
            done = "動く tool の分だけ写しました" if u.get("projected") else "写していません"
            matcher = u.get("matcher") or "(全部)"
            lines.append(f"- {u.get('event')} [{matcher}]: {reason}{f' ({what})' if what else ''}。{done}")
    missing = sorted(e for e in m["hookEnv"] if e.startswith("CLAUDE_") and e not in PROVIDED_ENV)
    if missing:
        lines.append(f"Codex では値が無い変数を hook が使います: {', '.join(missing)}")
    return lines


def hooks_state(m: dict, client: str, target: str, project: str) -> tuple[str, int, int]:
    """(状態, 入れる件数, 入っている件数)。状態は none・installed・missing・outdated。"""
    want = pack_groups(m, client, project)
    have = ours_only(load_settings(target), m["slug"])
    if not want and not have:
        return "none", 0, 0
    if canonical(want) == canonical(have):
        return "installed", count(want), count(have)
    return ("missing" if not have else "outdated"), count(want), count(have)


def run_hooks(args: argparse.Namespace, m: dict) -> int:
    client = args.client
    project = project_dir(args)
    target = hooks_target(args, project)
    slug = m["slug"]
    label = CLIENT_LABEL[client]
    note = scope_note(project, [target])
    if args.action == "print":
        doc: dict = {"client": client, "target": target, "hooks": pack_groups(m, client, project)}
        if client == "codex":
            doc["codexUnreachable"] = m["hooks"]["codexUnreachable"]
            doc["notes"] = codex_notes(m)
        if note:
            # stdout は JSON のまま読めるように、注意は stderr に出す。
            print(note, file=sys.stderr)
        print(json.dumps(doc, ensure_ascii=False, indent=2))
        return EXIT_OK
    if args.action == "status":
        if note:
            print(note)
        state, want, have = hooks_state(m, client, target, project)
        text = {
            "none": f"{slug} には {label} に入れる hook がありません",
            "installed": f"{slug} の hook は入っています ({want} 件): {target}",
            "missing": f"{slug} の hook は入っていません ({want} 件を入れられます): {target}",
            "outdated": f"{slug} の hook は古い版です (入っているのは {have} 件、今の版は {want} 件): {target}",
        }[state]
        print(text)
        if client == "codex":
            print("\n".join(codex_notes(m)))
        return EXIT_OK if state in ("none", "installed") else EXIT_NOT_READY
    guard_writes(project, [target], f"hooks {args.action}")
    settings = load_settings(target)
    cleaned, removed = without_slug(settings, slug)
    if args.action == "uninstall":
        if removed:
            write_settings(target, cleaned)
        print(f"{slug} の hook を {removed} 件外しました: {target}")
        return EXIT_OK
    groups = pack_groups(m, client, project)
    if groups or removed:
        write_settings(target, with_groups(cleaned, groups))
    if not groups:
        print(f"{slug} には {label} に入れる hook がありません (前の {removed} 件は外しました): {target}")
    else:
        print(f"{slug} の hook を {count(groups)} 件入れました (前の {removed} 件は外しました): {target}")
    if client == "claude":
        print(f"{CLAUDE_HOOKS_NOTE}外すときは hooks uninstall です。")
    else:
        print("\n".join(codex_notes(m)))
        print("外すときは hooks uninstall --client codex です。")
    return EXIT_OK


# ---- subagent ----

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?\r?\n)?---[ \t]*(?:\r?\n|\Z)", re.S)


def agent_marker(slug: str) -> str:
    return f"# {AGENT_MARK}={slug}"


def agents_dir(client: str, project: str) -> str:
    return os.path.join(project, f".{client}", "agents")


def agent_file(client: str, project: str, name: str) -> str:
    return os.path.join(agents_dir(client, project), f"{name}.{'md' if client == 'claude' else 'toml'}")


def codex_agent_name(name: str) -> str:
    """Codex の custom agent の name は英数と _ にする (repo の aidd-agent-kit と同じ)。"""
    return name.replace("-", "_")


def read_pack_text(rel: str) -> str:
    path = os.path.join(PACK_ROOT, rel)
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise Stop(f"pack の {rel} を読めません ({e})") from None
    except UnicodeDecodeError:
        raise Stop(f"pack の {rel} が UTF-8 ではありません") from None


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """(frontmatter の中身, 本文)。frontmatter が無ければ (None, 全文)。"""
    mt = FRONTMATTER_RE.match(text)
    if not mt:
        return None, text
    return (mt.group(1) or ""), text[mt.end():]


def path_lines(a: dict, client: str) -> list[str]:
    """subagent に渡す、手元の path の読み替え (CLAUDE_SKILL_DIR は skill の中の agent だけ)。"""
    root = PACK_ROOT
    env = [f"CLAUDE_PLUGIN_ROOT={sh_quote(root)}", f"PLUGIN_ROOT={sh_quote(root)}"]
    lines = [f"本文の ${{CLAUDE_PLUGIN_ROOT}}・${{PLUGIN_ROOT}} は {root} です。"]
    if a.get("skill"):
        skill_dir = os.path.join(root, "skills", a["skill"])
        env.append(f"CLAUDE_SKILL_DIR={sh_quote(skill_dir)}")
        lines.append(f"${{CLAUDE_SKILL_DIR}} は {skill_dir} (skill {a['skill']} の dir) です。")
    source_dir = os.path.dirname(os.path.join(root, a["path"]))
    lines.append(f"本文の相対 path (例: ../references/x.md) は、元の定義のある {source_dir} から数えます。")
    lines.append(f"Bash で script を呼ぶときは、先に export {' '.join(env)} を流します (Bash の呼び出しをまたぐと消えます)。")
    if client == "codex":
        lines.append(
            f"定義の tools ({a['tools'] or '指定なし'}) と model ({a['model'] or '指定なし'}) は Codex では強制されません。"
            "使う道具はこの範囲に絞ります。"
        )
    return lines


def claude_agent_text(m: dict, a: dict) -> str:
    fm, body = split_frontmatter(read_pack_text(a["path"]))
    if fm is None:
        # frontmatter の無い定義は、manifest の値で作る (JSON の文字列は YAML としても読める)。
        keys = [("name", a["name"]), ("description", a["description"]), ("tools", a["tools"]), ("model", a["model"])]
        fm = "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in keys if v)
    if fm and not fm.endswith("\n"):
        fm += "\n"
    note = [f"この subagent は MCP「{m['slug']}」の runtime pack から入れました (外すときは runtime.py agents uninstall)。"]
    note += path_lines(a, "claude")
    pre = "\n".join(f"> {line}" for line in note)
    return f"---\n{agent_marker(m['slug'])}\n{fm}---\n\n{pre}\n\n{body.lstrip(chr(10))}"


def toml_string(s: str, multiline: bool = False) -> str:
    """TOML の basic string の中身 (\\ と " と制御文字を escape する)。"""
    out = []
    for ch in s.replace("\r\n", "\n"):
        o = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\n" if multiline else "\\n")
        elif ch == "\t":
            out.append("\t" if multiline else "\\t")
        elif o < 0x20 or o == 0x7F:
            out.append(f"\\u{o:04X}")
        else:
            out.append(ch)
    return "".join(out)


def codex_agent_text(m: dict, a: dict) -> str:
    _, body = split_frontmatter(read_pack_text(a["path"]))
    note = [f"この custom agent は MCP「{m['slug']}」の subagent「{a['name']}」です (runtime pack の {a['path']})。"]
    note += path_lines(a, "codex")
    instructions = "\n".join(note) + "\n\n" + body.lstrip("\n")
    return (
        f"{agent_marker(m['slug'])}\n"
        f"# MCP「{m['slug']}」の runtime pack から runtime.py agents install --client codex で入れました。\n"
        "# model・sandbox_mode・approval は書かず、親の session から引き継ぎます (権限を広げない)。\n"
        f'name = "{toml_string(codex_agent_name(a["name"]))}"\n'
        f'description = "{toml_string(a["description"])}"\n'
        f'developer_instructions = """\n{toml_string(instructions, multiline=True)}"""\n'
    )


def agent_text(m: dict, a: dict, client: str) -> str:
    return claude_agent_text(m, a) if client == "claude" else codex_agent_text(m, a)


def owner_of(path: str) -> str | None:
    """file に付いた印の slug (先頭の 2 行だけを見る)。印が無ければ None。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            head = [f.readline().rstrip("\r\n") for _ in range(2)]
    except OSError:
        return None
    for line in head:
        if line.startswith(f"# {AGENT_MARK}="):
            return line.split("=", 1)[1]
    return None


def read_text(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def agents_plan(m: dict, client: str, project: str) -> tuple[list[dict], list[str], list[str]]:
    """(manifest の agent ごとの状態, 上書きできない file, manifest に無い自分の file)。

    状態は installed (最新)・outdated (自分の印で中身が古い)・missing・foreign (印の無い、または別の plugin の file)。
    """
    slug = m["slug"]
    rows: list[dict] = []
    conflicts: list[str] = []
    for a in m["agents"]:
        path = agent_file(client, project, a["name"])
        want = agent_text(m, a, client)
        if os.path.islink(path) or (os.path.exists(path) and not os.path.isfile(path)):
            state = "foreign"
        elif not os.path.exists(path):
            state = "missing"
        elif owner_of(path) != slug:
            state = "foreign"
        else:
            state = "installed" if read_text(path) == want else "outdated"
        if state == "foreign":
            other = owner_of(path) if os.path.isfile(path) and not os.path.islink(path) else None
            conflicts.append(f"{path}{f' (plugin {other} が入れたもの)' if other else ' (印の無い file)'}")
        rows.append({"name": a["name"], "file": path, "state": state, "text": want, "agent": a})
    names = {os.path.basename(r["file"]) for r in rows}
    stale: list[str] = []
    d = agents_dir(client, project)
    ext = ".md" if client == "claude" else ".toml"
    if os.path.isdir(d):
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if entry.endswith(ext) and entry not in names and os.path.isfile(p) and not os.path.islink(p):
                if owner_of(p) == slug:
                    stale.append(p)
    return rows, conflicts, stale


STATE_TEXT = {
    "installed": "入っています (最新)",
    "outdated": "古い版です (install で入れ替えます)",
    "missing": "入っていません",
    "foreign": "同じ名前の別の file があります (触りません)",
}


def run_agents(args: argparse.Namespace, m: dict) -> int:
    client = args.client
    project = project_dir(args)
    slug = m["slug"]
    label = CLIENT_LABEL[client]
    rows, conflicts, stale = agents_plan(m, client, project)
    touched = [agents_dir(client, project)] + [r["file"] for r in rows] + stale
    note = scope_note(project, touched)
    if args.action == "print":
        if note:
            # stdout は JSON のまま読めるように、注意は stderr に出す。
            print(note, file=sys.stderr)
        doc = {
            "client": client,
            "dir": agents_dir(client, project),
            "agents": [
                {
                    "name": r["name"],
                    **({"codexName": codex_agent_name(r["name"])} if client == "codex" else {}),
                    "file": r["file"],
                    "state": r["state"],
                    "description": r["agent"]["description"],
                    "tools": r["agent"]["tools"],
                    "model": r["agent"]["model"],
                    "source": os.path.join(PACK_ROOT, r["agent"]["path"]),
                    **({"skill": r["agent"]["skill"]} if r["agent"].get("skill") else {}),
                }
                for r in rows
            ],
            "stale": stale,
        }
        print(json.dumps(doc, ensure_ascii=False, indent=2))
        return EXIT_OK
    if args.action == "status":
        if note:
            print(note)
        if not rows and not stale:
            print(f"{slug} には {label} に入れる subagent がありません")
            return EXIT_OK
        for r in rows:
            print(f"- {r['name']}: {STATE_TEXT[r['state']]}: {r['file']}")
        for p in stale:
            print(f"- (今の版に無い) {p}: install で外します")
        ready = all(r["state"] == "installed" for r in rows) and not stale
        print(f"{slug} の subagent は{'すべて入っています' if ready else 'まだ揃っていません'} ({len(rows)} 件)")
        return EXIT_OK if ready else EXIT_NOT_READY
    guard_writes(project, touched, f"agents {args.action}")
    if args.action == "uninstall":
        mine = [r["file"] for r in rows if r["state"] in ("installed", "outdated")] + stale
        for p in mine:
            os.unlink(p)
        print(f"{slug} の subagent を {len(mine)} 件外しました: {agents_dir(client, project)}")
        skipped = [r["file"] for r in rows if r["state"] == "foreign"]
        if skipped:
            print(f"印の無い (または別の plugin の) file は触っていません: {', '.join(skipped)}")
        return EXIT_OK
    # install: 上書きできない file が 1 つでもあれば、何も書かずに止める。
    if conflicts:
        raise Stop(
            "同じ名前の file が既にあるので、subagent を入れませんでした (上書きしません):\n"
            + "\n".join(f"  {c}" for c in conflicts)
            + "\n利用者の file なら名前を変えるか退けてから、もう一度 install します。",
            EXIT_CONFLICT,
        )
    written = 0
    for r in rows:
        if r["state"] != "installed":
            atomic_write(r["file"], r["text"])
            written += 1
    for p in stale:
        os.unlink(p)
    print(
        f"{slug} の subagent を {len(rows)} 件そろえました (書いたのは {written} 件、今の版に無い {len(stale)} 件は外しました):"
        f" {agents_dir(client, project)}"
    )
    if client == "claude":
        print("Claude Code を開き直すか /agents で確かめると、subagent として呼べます。外すときは agents uninstall です。")
    else:
        print(
            "Codex は project の .codex/agents/ を、trusted な project でだけ読みます。"
            "name の - は _ にしてあります (例: "
            f"{codex_agent_name(rows[0]['name']) if rows else 'my_agent'})。外すときは agents uninstall --client codex です。"
        )
    return EXIT_OK


# ---- 依存 (setup) ----


def setup_done_path() -> str:
    return os.path.join(PACK_ROOT, META_DIR, SETUP_DONE)


def setup_state(m: dict) -> str:
    """none・done・missing。"""
    if not m["setup"]:
        return "none"
    done = read_text(setup_done_path())
    want = json.dumps(m["setup"], ensure_ascii=False, sort_keys=True)
    return "done" if done is not None and done.strip() == want else "missing"


# PREP_TEXT.setupSkipped の写しに「skippedScripts の script」を足した文 (理由は runtime-py-text.test.ts の表)。
SKIPPED_NOTE = (
    "--ignore-scripts なので、依存の install script (例: playwright の browser を取りに行く postinstall) と、"
    "skippedScripts の script は動きません。要る段があれば、利用者に確かめてから手で動かします。"
)


def run_setup(args: argparse.Namespace, m: dict) -> int:
    slug = m["slug"]
    if args.action == "print":
        steps = [{**s, "dir": os.path.normpath(os.path.join(PACK_ROOT, s["cwd"]))} for s in m["setup"]]
        print(json.dumps({"setup": steps, "note": SKIPPED_NOTE if steps else ""}, ensure_ascii=False, indent=2))
        return EXIT_OK
    state = setup_state(m)
    if args.action == "status":
        print(
            {
                "none": f"{slug} には入れる依存がありません",
                "done": f"{slug} の依存は入れてあります ({len(m['setup'])} 件)",
                "missing": f"{slug} の依存はまだ入れていません ({len(m['setup'])} 件)",
            }[state]
        )
        return EXIT_NOT_READY if state == "missing" else EXIT_OK
    for s in m["setup"]:
        cwd = os.path.normpath(os.path.join(PACK_ROOT, s["cwd"]))
        if s["needs"] and shutil.which(s["needs"]) is None:
            raise Stop(f"{s['needs']} が見つかりません。入れてから、もう一度 setup run を流します")
        print(f"$ (cd {sh_quote(cwd)} && {s['run']})", flush=True)
        try:
            done = subprocess.run(shlex.split(s["run"]), cwd=cwd, check=False)
        except OSError as e:
            raise Stop(f"{s['run']} を動かせませんでした ({e})") from None
        if done.returncode != 0:
            raise Stop(f"{s['run']} が exit {done.returncode} で終わりました ({cwd})")
    atomic_write(setup_done_path(), json.dumps(m["setup"], ensure_ascii=False, sort_keys=True) + "\n")
    print(f"{slug} の依存を入れました ({len(m['setup'])} 件)。{SKIPPED_NOTE if m['setup'] else ''}")
    return EXIT_OK


# ---- まとめての状態 ----


def run_status(args: argparse.Namespace, m: dict) -> int:
    client = args.client
    project = project_dir(args)
    flag = f" --client {client}"
    lines = [f"{m['slug']} v{m['version']} の手元の準備 ({CLIENT_LABEL[client]}・project: {project})"]
    ready = True
    note = scope_note(project, [hooks_target(args, project), agents_dir(client, project)])
    if note:
        lines.append(note)

    s = setup_state(m)
    if s == "missing":
        ready = False
        lines.append("- 依存: まだ入れていません → setup print で内容を見せ、同意を得てから setup run")
    else:
        lines.append(f"- 依存: {'入れてあります' if s == 'done' else 'ありません'}")

    try:
        state, want, _ = hooks_state(m, client, hooks_target(args, project), project)
    except Stop as e:
        ready = False
        lines.append(f"- hook: 書き先を読めません ({e})")
    else:
        if state in ("missing", "outdated"):
            ready = False
            what = "入っていません" if state == "missing" else "古い版です"
            lines.append(f"- hook: {what} ({want} 件) → hooks print{flag} で内容を見せ、同意を得てから hooks install{flag}")
        else:
            lines.append(f"- hook: {'入っています' if state == 'installed' else 'ありません'}")

    rows, conflicts, stale = agents_plan(m, client, project)
    if not rows and not stale:
        lines.append("- subagent: ありません")
    elif conflicts:
        ready = False
        lines.append(f"- subagent: 同じ名前の別の file があるので入れられません ({len(conflicts)} 件) → agents status{flag} で確かめます")
    elif all(r["state"] == "installed" for r in rows) and not stale:
        lines.append(f"- subagent: 入っています ({len(rows)} 件)")
    else:
        ready = False
        lines.append(f"- subagent: 揃っていません ({len(rows)} 件) → agents print{flag} で内容を見せ、同意を得てから agents install{flag}")

    if client == "codex" and (m["hooks"]["codex"] or m["hooks"]["codexUnreachable"]):
        lines.extend(codex_notes(m))
    lines.append("準備済みです" if ready else f"未準備の項目があります。{DECLINED_NOTE}")
    print("\n".join(lines))
    return EXIT_OK if ready else EXIT_NOT_READY


def run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="runtime.py", description="runtime pack の部品を手元の project に入れる")
    sub = parser.add_subparsers(dest="area", required=True)

    def client_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--client", choices=CLIENTS, default="claude", help="入れる先の client (既定: claude)")
        p.add_argument("--project", help="project の dir (既定は client による。docstring を見てください)")

    status = sub.add_parser("status", help="依存・hook・subagent が入っているかをまとめて見る")
    client_args(status)
    status.set_defaults(settings=None)
    setup = sub.add_parser("setup", help="依存を見る・入れる")
    setup.add_argument("action", choices=["print", "status", "run"])
    hooks = sub.add_parser("hooks", help="hook を見る・入れる・外す")
    hooks.add_argument("action", choices=["print", "status", "install", "uninstall"])
    client_args(hooks)
    hooks.add_argument("--settings", help="書き先の file (既定: claude は .claude/settings.local.json、codex は .codex/hooks.json)")
    agents = sub.add_parser("agents", help="subagent を見る・入れる・外す")
    agents.add_argument("action", choices=["print", "status", "install", "uninstall"])
    client_args(agents)
    args = parser.parse_args(argv)

    m = load_manifest()
    if args.area == "status":
        return run_status(args, m)
    if args.area == "setup":
        return run_setup(args, m)
    if args.area == "hooks":
        return run_hooks(args, m)
    return run_agents(args, m)


def main() -> int:
    try:
        return run(sys.argv[1:])
    except Stop as e:
        print(f"止めました: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
