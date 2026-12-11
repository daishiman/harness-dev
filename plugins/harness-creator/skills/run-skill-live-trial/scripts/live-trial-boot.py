#!/usr/bin/env python3
# /// script
# name: live-trial-boot
# purpose: 隔離 claude セッションを tmux 上で起動し READY まで待つ (session UUID 固定で transcript を決定的に引けるようにする)。
# inputs:
#   - argv: <session> <cwd> --run-id ID [--workdir PATH] [--claude-executable ABS_PATH] [--model M] [--session-id UUID] [--target-skill plugin:skill] [--audit-fork-ledger PATH] [--self-test]
#   - env: BOOT_TIMEOUT(90) BOOT_GRACE(3)、hook routing 変数 (tmux stale 値を session 単位で上書き)
# outputs:
#   - stdout: "READY: <session> (Ns) MODEL:<model|default> OWNER_PID:<pid> SESSION_ID:<uuid>" / BOOT_FAIL / TIMEOUT
#   - exit: 0=READY / 1=BOOT_FAIL・TIMEOUT / 2=usage・denylist / 3=BLOCKED (tmux 不在)
# contexts: [C, E]
# network: false
# write-scope: --workdir 配下に起動ごとの一時ディレクトリを作る
# dependencies: []
# requires-python: ">=3.10"
# ///
"""本物の claude を別 tmux プロセスで起動する (fork subagent では自走/入れ子/hook が再現できないため)。

- model 省略/空 = ユーザー既定 model。指定時は claude コマンド行に --model を焼き込む
  (env 継承は tmux 越しに不確実なためコマンドライン焼き込みが唯一確実)。
- 注意: claude は --model を起動時検証しない (実測 v2.1.173: 不正 model でも READY まで
  到達し初 turn でエラー)。BOOT_FAIL が捕まえるのは claude 不在 / 即 crash のみ —
  実走 model の検証は live-trial-verdict.py の transcript 機械 gate で行う。
- --session-id で transcript を ~/.claude/projects/*/<uuid>.jsonl に決定的に固定する
  (transcript は初 prompt 送信時に生成されるため READY 検知自体は TUI capture で行う)。
- trial の workdir (task.md / out/ / verdict) は eval-log/<plugin>/<skill>/live-trial/<run-id>/
  固定 (SKILL.md 準備局面参照)。旧 AG 版の $HOME/playground fallback / .mso は全廃。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
import time
import uuid
from pathlib import Path

_MODEL_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_PLUGIN_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_SKILL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_READY_RE = re.compile(
    r"for shortcuts|^❯[ \u00a0]+(?:Try\b[^\r\n]*|[ \u00a0]*)$",
    re.MULTILINE,
)
_BYPASS_CONFIRM_MARKERS = (
    "WARNING: Claude Code running in Bypass Permissions mode",
    "1. No, exit",
    "2. Yes, I accept",
    "Enter to confirm",
)
_BYPASS_OPTION_RE = re.compile(r"^(❯[ \u00a0]+)?(?:(1|2)\. )?(No, exit|Yes, I accept)$")
_BYPASS_FOOTERS = {"enter to confirm", "enter to confirm · esc to cancel"}
# pane_current_command 実測: claude (native binary) 起動中は版数文字列 (node とは限らない)
# → whitelist でなく shell blacklist (+ 空 = tmux 消失) 固定で判定。ワイルドカード不使用
# (`*sh` は ssh 等を誤爆)。既知 shell は初回同意の応答対象からも除外する。
_SHELL_BLACKLIST = {"zsh", "bash", "sh", "fish", "dash", "csh", "tcsh", "ksh",
                    "mksh", "nu", "pwsh", "powershell", ""}
_SESSION_SCOPED_ENV = ("SYSTEM_SPEC_AUDIT_FORK_LEDGER",)
_DENIED_TRIAL_TOOLS = (
    "Artifact", "CronCreate", "CronDelete", "PushNotification", "RemoteTrigger",
    "ScheduleWakeup", "SendFeedback", "SendMessage", "WebFetch", "WebSearch", "mcp__*",
)


def _load_sibling(stem: str):
    path = Path(__file__).resolve().parent / f"{stem}.py"
    spec = importlib.util.spec_from_file_location(stem.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def valid_model(model: str) -> bool:
    return not model or bool(_MODEL_RE.fullmatch(model))


def valid_session_id(session_id: str) -> bool:
    return bool(_SESSION_ID_RE.fullmatch(session_id)) and ".." not in session_id


def resolve_audit_fork_ledger(value: str, cwd: str) -> str:
    """Resolve an explicit trial ledger without allowing it outside the trial repo.

    The evaluator hook uses this value asynchronously inside tmux.  Keeping the
    destination under ``cwd`` prevents a trial invocation from silently routing
    its append-only evidence into a shared worktree or an arbitrary location.
    """
    if not value:
        return ""
    root = Path(cwd).resolve()
    candidate = Path(value)
    resolved = (candidate if candidate.is_absolute() else root / candidate).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"audit fork ledger escapes trial repo: {resolved}") from exc
    if resolved.name != "audit-fork-ledger.jsonl":
        raise ValueError("audit fork ledger filename must be audit-fork-ledger.jsonl")
    return str(resolved)


def _resolve_plugin_dir(root: Path, plugin_slug: str, *, purpose: str) -> Path:
    plugins_root = (root / "plugins").resolve()
    candidate = (plugins_root / plugin_slug).resolve()
    try:
        candidate.relative_to(plugins_root)
    except ValueError as exc:
        raise ValueError(f"{purpose} plugin escapes cwd/plugins: {candidate}") from exc
    if not candidate.is_dir():
        raise ValueError(f"{purpose} plugin directory not found: {candidate}")
    manifest_path = candidate / ".claude-plugin" / "plugin.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"{purpose} plugin manifest read/parse error: {manifest_path}: {exc}"
        ) from exc
    if not isinstance(manifest, dict) or manifest.get("name") != plugin_slug:
        actual = manifest.get("name") if isinstance(manifest, dict) else None
        raise ValueError(
            f"{purpose} plugin manifest name mismatch: "
            f"expected={plugin_slug} actual={actual}"
        )
    return candidate


def _manifest_dependency_slugs(plugin_dir: Path) -> tuple[str, ...]:
    """Return ``.claude-plugin/plugin.json`` の ``dependencies``.

    ホストは未解決依存を持つplugin自体をfail-closedで登録しない。ここに挙がる
    slugをargvへ入れ損ねると、target pluginのskillが1つも登録されないまま
    trialだけが成功したように進むため、skill単位のnarrowing対象にできない。
    """
    manifest_path = plugin_dir / ".claude-plugin" / "plugin.json"
    if not manifest_path.is_file():
        raise ValueError(f"target plugin manifest not found: {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"target plugin manifest read/parse error: {manifest_path}: {exc}"
        ) from exc
    if not isinstance(manifest, dict):
        raise ValueError(f"target plugin manifest must be an object: {manifest_path}")
    dependencies = manifest.get("dependencies", [])
    if not isinstance(dependencies, list) or not all(
        isinstance(item, str) and _PLUGIN_SLUG_RE.fullmatch(item) for item in dependencies
    ):
        raise ValueError(
            f"target plugin manifest dependencies must be plugin slug strings: {manifest_path}"
        )
    if len(dependencies) != len(set(dependencies)):
        raise ValueError(f"target plugin manifest dependencies contains duplicates: {manifest_path}")
    if plugin_dir.name in dependencies:
        raise ValueError(f"target plugin manifest dependencies contains self: {manifest_path}")
    return tuple(sorted(dependencies))


def _merge_dependency_slugs(
    manifest_slugs: tuple[str, ...],
    contract_slugs: tuple[str, ...],
) -> tuple[str, ...]:
    """argvへloadすべきdirect dependency slugを決定する。

    ``manifest_slugs`` はhostがplugin登録の前提として要求する必須集合、
    ``contract_slugs`` はpackage-contractがskill単位へ絞り込んだ集合。

    両者は別軸の宣言である。manifestの ``dependencies`` は公式marketplaceの
    runtime provider解決 (validate-plugin-completeness DEP-001) を担い、
    ``depends_on`` はharness sidecarのpackage-level allow-listなので、
    manifest側がsidecarに載っていないのは正常であり不一致ではない。
    manifest側はskill単位でnarrowingできない (欠けるとtarget pluginごと
    未登録になる) ため、常にunionを取る。
    """
    return tuple(sorted(set(manifest_slugs) | set(contract_slugs)))


def _declared_dependency_slugs(plugin_dir: Path, skill_name: str) -> tuple[str, ...]:
    """Return only the direct plugins needed by ``skill_name``.

    ``depends_on`` remains the package-level allow-list.  When the optional
    ``skill_dependencies`` map is present it narrows runtime loading per skill;
    an absent map preserves the legacy behavior of loading every direct
    dependency.  This keeps old contracts working while preventing one
    dependency change from forcing unrelated live trials to reload and rerun.
    """
    contract_path = plugin_dir / "references" / "package-contract.json"
    if not contract_path.is_file():
        return ()
    try:
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"target package contract read/parse error: {contract_path}: {exc}"
        ) from exc
    if not isinstance(contract, dict) or contract.get("plugin_name") != plugin_dir.name:
        actual = contract.get("plugin_name") if isinstance(contract, dict) else None
        raise ValueError(
            "target package contract plugin_name mismatch: "
            f"expected={plugin_dir.name} actual={actual}"
        )
    depends = contract.get("depends_on", [])
    if not isinstance(depends, list) or not all(
        isinstance(item, str) and _PLUGIN_SLUG_RE.fullmatch(item)
        for item in depends
    ):
        raise ValueError(
            f"target package contract depends_on must be plugin slug strings: {contract_path}"
        )
    if len(depends) != len(set(depends)):
        raise ValueError(f"target package contract depends_on contains duplicates: {contract_path}")
    if plugin_dir.name in depends:
        raise ValueError(f"target package contract depends_on contains self: {contract_path}")
    scoped = contract.get("skill_dependencies")
    if scoped is None:
        return tuple(sorted(depends))
    if not isinstance(scoped, dict):
        raise ValueError(
            f"target package contract skill_dependencies must be an object: {contract_path}"
        )
    known_skills = set(
        contract.get("entry_points", {}).get("skills", [])
        if isinstance(contract.get("entry_points"), dict) else []
    )
    for declared_skill, dependencies in scoped.items():
        if not isinstance(declared_skill, str) or not _SKILL_NAME_RE.fullmatch(declared_skill):
            raise ValueError(
                f"target package contract skill_dependencies has invalid skill: {declared_skill!r}"
            )
        if known_skills and declared_skill not in known_skills:
            raise ValueError(
                "target package contract skill_dependencies references an undeclared "
                f"entry point: {declared_skill}"
            )
        if not isinstance(dependencies, list) or not all(
            isinstance(item, str) and _PLUGIN_SLUG_RE.fullmatch(item)
            for item in dependencies
        ):
            raise ValueError(
                "target package contract skill_dependencies values must be plugin slug "
                f"arrays: {declared_skill}"
            )
        if len(dependencies) != len(set(dependencies)):
            raise ValueError(
                f"target package contract skill_dependencies contains duplicates: {declared_skill}"
            )
        undeclared = sorted(set(dependencies) - set(depends))
        if undeclared:
            raise ValueError(
                "target package contract skill_dependencies must be a subset of depends_on: "
                f"{declared_skill} -> {undeclared}"
            )
    return tuple(sorted(scoped.get(skill_name, [])))


def resolve_target_plugin_dirs(cwd: str, target_skill: str) -> tuple[Path, ...]:
    """qualified targetと宣言済みdirect dependenciesをcwd内へ固定する。

    plain skill name/空は後方互換のため空tuple。`plugin:skill` はtargetの
    package-contract.depends_onだけを追加loadし、未宣言pluginはargvへ入れない。
    """
    target = str(target_skill or "").strip()
    if ":" not in target:
        return ()
    if target.count(":") != 1:
        raise ValueError(f"invalid qualified target skill: {target}")
    plugin_slug, skill_name = target.split(":", 1)
    if not _PLUGIN_SLUG_RE.fullmatch(plugin_slug):
        raise ValueError(f"invalid target plugin slug: {plugin_slug}")
    if not _SKILL_NAME_RE.fullmatch(skill_name):
        raise ValueError(f"invalid target skill name: {skill_name}")

    root = Path(cwd).resolve()
    candidate = _resolve_plugin_dir(root, plugin_slug, purpose="target")
    skill_file = candidate / "skills" / skill_name / "SKILL.md"
    if not skill_file.is_file():
        raise ValueError(f"target skill not found in pinned plugin: {skill_file}")
    dependencies = tuple(
        _resolve_plugin_dir(root, dependency, purpose="declared dependency")
        for dependency in _merge_dependency_slugs(
            _manifest_dependency_slugs(candidate),
            _declared_dependency_slugs(candidate, skill_name),
        )
    )
    return (candidate, *dependencies)


def resolve_target_plugin_dir(cwd: str, target_skill: str) -> Path | None:
    """Compatibility wrapper returning only the target plugin directory."""
    plugin_dirs = resolve_target_plugin_dirs(cwd, target_skill)
    return plugin_dirs[0] if plugin_dirs else None


def _normalize_plugin_dirs(
    plugin_dirs: str | Path | tuple[str | Path, ...] | list[str | Path] | None,
) -> tuple[Path, ...]:
    if plugin_dirs is None:
        return ()
    values = (plugin_dirs,) if isinstance(plugin_dirs, (str, Path)) else tuple(plugin_dirs)
    resolved: list[Path] = []
    for plugin_dir in values:
        path = Path(plugin_dir).resolve()
        if not path.is_dir():
            raise ValueError(f"plugin directory not found: {path}")
        if path in resolved:
            raise ValueError(f"duplicate plugin directory: {path}")
        resolved.append(path)
    return tuple(resolved)


def resolve_claude_executable(value: str = "") -> str:
    """caller の PATH または明示絶対 path を起動前に固定する。"""
    candidate = value or shutil.which("claude")
    if not candidate:
        raise ValueError(
            "claude executable not found in caller PATH; "
            "if only Codex is installed, plan with --runtime codex (manage-codex-live-trial.py)"
        )
    if any(char in candidate for char in "\x00\n\r"):
        raise ValueError("invalid claude executable path")
    path = Path(candidate)
    if not path.is_absolute():
        raise ValueError("claude executable must be an absolute path")
    try:
        resolved = path.resolve()
    except (OSError, RuntimeError) as exc:
        raise ValueError("claude executable path cannot be resolved") from exc
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise ValueError("claude executable must be an executable file")
    return str(resolved)


def build_claude_argv(
    session_id: str, model: str,
    plugin_dir: str | Path | tuple[str | Path, ...] | list[str | Path] | None = None,
    *, claude_executable: str = "",
) -> tuple[str, ...]:
    """validated values からだけ claude argv を構成する。"""
    if not valid_session_id(session_id):
        raise ValueError(f"invalid session id: {session_id}")
    if not valid_model(model):
        raise ValueError(f"invalid model: {model}")
    # trust 済み project 前提。多数のツール呼びを止めないため bypass で起動
    argv = [
        resolve_claude_executable(claude_executable), "--session-id", session_id,
        "--dangerously-skip-permissions",
        # live-trial はplugin本体とそのhooksを --plugin-dir からロードし、
        # 無関係なuser/project settings driftはacceptance環境から除外する。
        # auth/sessionはsetting sourceと別系統のため維持される。
        "--setting-sources", "local",
        "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
        "--settings", json.dumps({"permissions": {"deny": _DENIED_TRIAL_TOOLS}}),
    ]
    if model:
        argv += ["--model", model]
    for resolved in _normalize_plugin_dirs(plugin_dir):
        argv += ["--plugin-dir", str(resolved)]
    return tuple(argv)


def build_claude_command(
    session_id: str, model: str,
    plugin_dir: str | Path | tuple[str | Path, ...] | list[str | Path] | None = None,
    *, claude_executable: str = "",
) -> str:
    """後方互換用の表示形。実起動は build_claude_argv を使う。"""
    return shlex.join(build_claude_argv(
        session_id, model, plugin_dir, claude_executable=claude_executable,
    ))


def _tail(text: str, n: int = 15) -> str:
    return "\n".join(text.rstrip().splitlines()[-n:])


def bypass_permissions_selection(text: str) -> tuple[str, str] | None:
    """既知の番号付き/native二択だけを識別し、形式と選択状態を返す。"""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines.count(_BYPASS_CONFIRM_MARKERS[0]) != 1:
        return None
    options = [(i, _BYPASS_OPTION_RE.fullmatch(line)) for i, line in enumerate(lines)]
    options = [(i, match) for i, match in options if match]
    if len(options) != 2:
        return None
    option_indices = {i for i, _match in options}
    if any(i not in option_indices and re.match(r"^(?:❯|\d+\.)[ \u00a0]+", line)
           for i, line in enumerate(lines)):
        return None
    (first_i, first), (second_i, second) = options
    if (first_i <= lines.index(_BYPASS_CONFIRM_MARKERS[0])
            or second_i != first_i + 1 or second_i + 1 != len(lines) - 1
            or lines[-1].casefold() not in _BYPASS_FOOTERS):
        return None
    if (first.group(3), second.group(3)) != ("No, exit", "Yes, I accept"):
        return None
    numbers = (first.group(2), second.group(2))
    if numbers not in (("1", "2"), (None, None)):
        return None
    if bool(first.group(1)) == bool(second.group(1)):
        return None
    return ("numbered" if numbers[0] else "native", "no" if first.group(1) else "yes")


def is_bypass_permissions_confirm(text: str) -> bool:
    selection = bypass_permissions_selection(text)
    return selection is not None and selection[1] == "no"


def boot(backend, session: str, run_id: str, cwd: str, model: str, session_id: str,
         timeout: int, grace: int,
         plugin_dir: str | Path | tuple[str | Path, ...] | list[str | Path] | None = None,
         owner_pid: int | None = None, audit_fork_ledger: str = "",
         claude_executable: str = "", scratch_dir: str = "") -> int:
    # tmux 既定の対話 shell 起動→send-line に依存せず、検証済み
    # claude argv を pane の直接 shell-command として起動する。
    effective_owner_pid = os.getpid() if owner_pid is None else owner_pid
    environment_overrides = {
        name: os.environ.get(name, "") for name in _SESSION_SCOPED_ENV
    }
    if audit_fork_ledger:
        environment_overrides["SYSTEM_SPEC_AUDIT_FORK_LEDGER"] = audit_fork_ledger
    if scratch_dir:
        environment_overrides.update(TMPDIR=scratch_dir, TEMP=scratch_dir, TMP=scratch_dir)
    backend.new_session(
        session,
        cwd,
        command_argv=build_claude_argv(
            session_id, model, plugin_dir, claude_executable=claude_executable,
        ),
        run_id=run_id,
        owner_pid=effective_owner_pid,
        environment_overrides=environment_overrides,
    )
    bypass_confirmed = False
    for i in range(1, timeout + 1):
        cap = backend.capture_pane(session)
        cmd = backend.pane_current_command(session)
        at_shell = cmd in _SHELL_BLACKLIST
        selection = bypass_permissions_selection(cap)
        at_bypass_gate = _BYPASS_CONFIRM_MARKERS[0] in cap
        if selection and selection[1] == "no" and not at_shell and not bypass_confirmed:
            # `--dangerously-skip-permissions` 初回起動で出る既知gateだけを
            # 一度だけ受理する。他の質問/gateは自動応答しない。
            # 実TUIで数字`2`は選択移動として受理されないため、
            # option 1 から Down で1段移動し Enter で確定する。
            backend.send_keys(session, "Down")
            bypass_confirmed = True  # 選択再確認が失敗しても再試行/別gate受理しない。
            # TUIが選択移動をrenderする前にEnterを連続送信すると
            # option 1を確定し得るため、key境界を分ける。
            time.sleep(0.25)
            selected_cap = backend.capture_pane(session)
            selected_cmd = backend.pane_current_command(session)
            if (selected_cmd not in _SHELL_BLACKLIST
                    and bypass_permissions_selection(selected_cap) == (selection[0], "yes")):
                backend.send_keys(session, "Enter")
            else:
                print("BOOT_FAIL: bypass selection did not match the known confirmation")
                print("--- capture tail ---")
                print(_tail(selected_cap))
                backend.kill_session(session)
                return 1
            time.sleep(1)
            continue
        # READY = 「READY パターン + 前面プロセスが shell でない」の AND
        # (shell prompt の ❯ で偽 READY しない)。受理済みgateが
        # 残っている間もREADYにせず、実入力promptまで待つ。
        if not at_bypass_gate and not at_shell and _READY_RE.search(cap):
            print(
                f"READY: {session} ({i}s) MODEL:{model or 'default'} "
                f"OWNER_PID:{effective_owner_pid} SESSION_ID:{session_id}"
            )
            return 0
        # 死亡検出: direct process が即死すると tmux session が消失し
        # pane_current_command="" になる。後方互換の shell 復帰も同じ分岐。
        if at_shell and i > grace:
            print(f"BOOT_FAIL: claude exited before ready ({i}s)")
            print("--- capture tail ---")
            print(_tail(cap))
            backend.kill_session(session)
            return 1
        time.sleep(1)
    print(f"TIMEOUT: {session} did not boot in {timeout}s")
    print("--- capture tail ---")
    print(_tail(backend.capture_pane(session)))
    backend.kill_session(session)
    return 1


def _self_test() -> int:
    backend = _load_sibling("live-trial-backend")
    assert _MODEL_RE.match("claude-opus-4-8")
    assert not _MODEL_RE.match("bad model; rm -rf")
    assert valid_session_id("u-1")
    assert valid_session_id("550e8400-e29b-41d4-a716-446655440000")
    assert not valid_session_id("bad; touch /tmp/nope")
    assert not valid_session_id("../bad")
    gate = "\n".join(_BYPASS_CONFIRM_MARKERS).replace("1. No, exit", "❯ 1. No, exit")
    assert is_bypass_permissions_confirm(gate)
    assert not is_bypass_permissions_confirm(gate.replace("2. Yes, I accept", "2. Continue"))
    assert resolve_target_plugin_dir("/tmp", "plain-skill") is None
    assert resolve_target_plugin_dirs("/tmp", "plain-skill") == ()
    # manifest dependenciesはskill単位のnarrowingで落ちない (落ちると未登録になる)。
    assert _merge_dependency_slugs(("skill-governance-adapters",), ()) == (
        "skill-governance-adapters",
    )
    assert _merge_dependency_slugs(("b",), ("c", "a")) == ("a", "b", "c")
    assert _merge_dependency_slugs(("a",), ("a",)) == ("a",)
    assert backend.deny_target_skill("run-skill-live-trial")
    executable = resolve_claude_executable(sys.executable)
    argv = build_claude_argv("u-1", "claude-opus-4-8", claude_executable=executable)
    assert argv == (
        executable, "--session-id", "u-1", "--dangerously-skip-permissions",
        "--setting-sources", "local",
        "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
        "--settings", json.dumps({"permissions": {"deny": _DENIED_TRIAL_TOOLS}}),
        "--model", "claude-opus-4-8",
    )
    deny = json.loads(argv[argv.index("--settings") + 1])["permissions"]["deny"]
    assert {"SendFeedback", "RemoteTrigger", "mcp__*"} <= set(deny)
    cmd = build_claude_command("u-1", "claude-opus-4-8", claude_executable=executable)
    assert "--session-id u-1" in cmd and "--model claude-opus-4-8" in cmd
    assert "--model" not in build_claude_command("u-1", "", claude_executable=executable)
    print("OK: live-trial-boot self-test")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("session", nargs="?")
    ap.add_argument("cwd", nargs="?")
    ap.add_argument(
        "--run-id",
        default="",
        help="session の所有 run-id。session 名は lt-<run-id>[-<slug>] にする",
    )
    ap.add_argument("--model", default="", help="空=ユーザー既定 model。proof trial は full id 必須")
    ap.add_argument("--workdir", type=Path, help="cwd の eval-log 配下の証跡ディレクトリ。起動ごとの TMPDIR を作る")
    ap.add_argument("--claude-executable", default="",
                    help="Claude CLI の実行可能な絶対path。省略時はcaller PATHで解決して固定")
    ap.add_argument("--session-id", default="", help="transcript 固定用 UUID (省略時は自動生成)")
    ap.add_argument("--target-skill", default="",
                    help="被験 skill (denylist 再帰遮断の機械 gate。省略可だが指定推奨)")
    ap.add_argument(
        "--audit-fork-ledger",
        default="",
        help="trial repo 内の監査 fork 台帳。指定時だけ tmux session へ明示継承する",
    )
    ap.add_argument("--self-test", action="store_true")
    ns = ap.parse_args(argv)
    if ns.self_test:
        return _self_test()
    if not ns.session or not ns.cwd:
        ap.print_usage(sys.stderr)
        return 2

    backend = _load_sibling("live-trial-backend")
    if ns.target_skill and backend.deny_target_skill(ns.target_skill):
        print(f"[ERROR] DENYLIST: 被験 skill {ns.target_skill} は再帰遮断対象 "
              f"({sorted(backend.DENY_TARGET_SKILLS)})", file=sys.stderr)
        return 2
    if not backend.valid_session_name(ns.session):
        print(f"[ERROR] invalid session name: {ns.session}", file=sys.stderr)
        return 2
    if not backend.valid_run_id(ns.run_id):
        print(f"[ERROR] invalid or missing run-id: {ns.run_id}", file=sys.stderr)
        return 2
    if not backend.session_belongs_to_run(ns.session, ns.run_id):
        print(
            f"[ERROR] session {ns.session!r} does not belong to run-id "
            f"{ns.run_id!r}",
            file=sys.stderr,
        )
        return 2
    if not Path(ns.cwd).is_dir():
        print(f"[ERROR] cwd not found: {ns.cwd}", file=sys.stderr)
        return 2
    if not valid_model(ns.model):
        print(f"[ERROR] invalid model: {ns.model}", file=sys.stderr)
        return 2
    try:
        audit_fork_ledger = resolve_audit_fork_ledger(ns.audit_fork_ledger, ns.cwd)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2
    session_id = (ns.session_id or str(uuid.uuid4())).lower()
    if not valid_session_id(session_id):
        print(f"[ERROR] invalid session id: {session_id}", file=sys.stderr)
        return 2
    try:
        plugin_dirs = resolve_target_plugin_dirs(ns.cwd, ns.target_skill)
        claude_executable = resolve_claude_executable(ns.claude_executable)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2
    backend.require_tmux()
    scratch_dir = ""
    if ns.workdir is not None:
        try:
            repo = Path(ns.cwd).resolve()
            run_dir = (repo / ns.workdir).resolve(strict=True)
            relative = run_dir.relative_to(repo).parts
            if len(relative) < 2 or relative[0] != "eval-log":
                raise ValueError("--workdir must be inside eval-log")
            scratch_dir = tempfile.mkdtemp(dir=run_dir, prefix="tmp-")
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"[ERROR] --workdir must be a writable directory under cwd/eval-log: {exc}", file=sys.stderr)
            return 2
    timeout = int(os.environ.get("BOOT_TIMEOUT", "90"))
    grace = int(os.environ.get("BOOT_GRACE", "3"))
    return boot(
        backend, ns.session, ns.run_id, ns.cwd, ns.model, session_id, timeout, grace,
        plugin_dir=plugin_dirs, audit_fork_ledger=audit_fork_ledger,
        claude_executable=claude_executable, scratch_dir=scratch_dir,
    )


if __name__ == "__main__":
    raise SystemExit(main())
