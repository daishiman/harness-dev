"""runtime/runtime.py (runtime pack の依存・hook・subagent を手元の project に入れる) の試験。

流し方: python3 -I -m unittest discover -s test/runtime -p 'test_*.py'  (services/plugin-mcp で)
vitest は workers の中で動いて python を起動できないので、ここだけ unittest で回す。
書き先はすべて tmp の dir (~/.claude と ~/.codex には触らない)。
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE = os.path.normpath(os.path.join(HERE, "..", ".."))
RUNTIME_PY = os.path.join(SERVICE, "runtime", "runtime.py")
CASES = os.path.join(SERVICE, "scripts", "mcp-route-cases.json")
SLUG_TS = os.path.join(SERVICE, "src", "api", "slug.ts")

PRINT_ENV = 'printf "%s|%s|%s|%s" "${PLUGIN_ROOT:-x}" "${CLAUDE_PLUGIN_ROOT:-x}" "${CLAUDE_SKILL_DIR:-x}" "${CLAUDE_PROJECT_DIR:-x}"'

HOOKS_CLAUDE = {
    "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": PRINT_ENV, "timeout": 5}]}],
    "Stop": [{"hooks": [{"type": "command", "command": "true", "async": True}]}],
}
HOOKS_CODEX = {
    "PreToolUse": [{"matcher": "shell_command|exec_command|Bash", "hooks": [{"type": "command", "command": PRINT_ENV, "timeout": 5}]}],
}
UNREACHABLE = [{"event": "Stop", "matcher": "", "command": "true", "reason": "event", "projected": False}]

AGENT_MD = """---
name: helper
description: 手伝う
tools: Read, Bash
---

# 手伝う担当

script は "${CLAUDE_PLUGIN_ROOT}/scripts/a.py" で、C:\\path と \"\"\" も本文にあります。
"""

MANIFEST = {
    "schema": 1,
    "slug": "sample",
    "version": "1.0.0",
    "hooks": {"claude": HOOKS_CLAUDE, "codex": HOOKS_CODEX, "codexUnreachable": UNREACHABLE},
    "hookEnv": ["CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT"],
    "agents": [
        {"name": "helper", "description": "手伝う", "tools": "Read, Bash", "model": "", "path": "agents/helper.md"},
        {
            "name": "skill-checker",
            "description": "skill の中の担当",
            "tools": "",
            "model": "sonnet",
            "path": "skills/run-it/agents/skill-checker.md",
            "skill": "run-it",
        },
    ],
    "setup": [],
}


def load_runtime_module():
    spec = importlib.util.spec_from_file_location("plugin_mcp_runtime", RUNTIME_PY)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def make_pack(parent: str, name: str = "pack", **override: object) -> str:
    root = os.path.join(parent, name)
    manifest = copy.deepcopy(MANIFEST)
    manifest.update(copy.deepcopy(override))
    os.makedirs(os.path.join(root, "_plugin-mcp"))
    os.makedirs(os.path.join(root, "agents"))
    os.makedirs(os.path.join(root, "skills", "run-it", "agents"))
    shutil.copy(RUNTIME_PY, os.path.join(root, "_plugin-mcp", "runtime.py"))
    write_json(os.path.join(root, "_plugin-mcp", "manifest.json"), manifest)
    with open(os.path.join(root, "agents", "helper.md"), "w", encoding="utf-8") as f:
        f.write(AGENT_MD)
    with open(os.path.join(root, "skills", "run-it", "agents", "skill-checker.md"), "w", encoding="utf-8") as f:
        f.write("# frontmatter の無い定義\n\n${CLAUDE_SKILL_DIR}/references/a.md を読む。\n")
    return root


def write_json(path: str, data: object) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def edit_manifest(pack: str, **override: object) -> None:
    path = os.path.join(pack, "_plugin-mcp", "manifest.json")
    m = read(path)
    m.update(override)
    write_json(path, m)


# 手元の環境で値が変わる変数は外して流す (利用者全体の設定の dir は runtime.py の守りが見る)。
DROPPED_ENV = ("CLAUDE_PROJECT_DIR", "CLAUDE_CONFIG_DIR", "CODEX_HOME")


def run(pack: str, *args: str, env: dict | None = None, cwd: str | None = None) -> subprocess.CompletedProcess:
    base = {k: v for k, v in os.environ.items() if k not in DROPPED_ENV}
    return subprocess.run(
        [sys.executable, "-I", os.path.join(pack, "_plugin-mcp", "runtime.py"), *args],
        capture_output=True,
        text=True,
        env={**base, **(env or {})},
        cwd=cwd,
    )


def read(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_text(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def commands(settings: dict) -> list[str]:
    return [h["command"] for gs in settings.get("hooks", {}).values() for g in gs for h in g["hooks"]]


class NamesTest(unittest.TestCase):
    """名前の規則が scripts/mcp-route.ts の nameError と同じ (同じ表で試す)。"""

    def test_mcp_route_cases_の_names_の表(self) -> None:
        rt = load_runtime_module()
        rows = read(CASES)["names"]
        self.assertGreater(len(rows), 0)
        for row in rows:
            err = rt.name_error(row["kind"], row["name"])
            if row["ok"]:
                self.assertIsNone(err, row)
            else:
                self.assertIsNotNone(err, row)
                self.assertIn(row["error"], err, row)

    def test_末尾の改行や_64_字を超える名前は通さない(self) -> None:
        rt = load_runtime_module()
        self.assertIsNotNone(rt.name_error("plugin", "sample\n"))
        self.assertIsNone(rt.name_error("agent", "a" * rt.NAME_MAX))
        self.assertIsNotNone(rt.name_error("agent", "a" * (rt.NAME_MAX + 1)))

    def test_plugin_の_slug_は_slug_の正本と同じものだけを通す(self) -> None:
        rt = load_runtime_module()
        with open(SLUG_TS, encoding="utf-8") as f:
            m = re.search(r'export const SLUG_PATTERN = "([^"]+)";', f.read())
        self.assertIsNotNone(m, "src/api/slug.ts に SLUG_PATTERN が見つかりません")
        pattern = m.group(1)
        for name in ["harness-creator", "9-lives", "a", "a" * 64, "a" * 65, "-a", "A", "a_b", "a.b", "", "a\n"]:
            self.assertEqual(rt.name_error("plugin", name) is None, re.fullmatch(pattern, name) is not None, repr(name))


class ManifestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.proj = os.path.join(self.tmp, "proj")

    def assertStops(self, pack: str, needle: str) -> None:
        r = run(pack, "hooks", "install", "--project", self.proj)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("止めました", r.stderr)
        self.assertIn(needle, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".claude")))

    def test_知らない_schema_なら止める(self) -> None:
        self.assertStops(make_pack(self.tmp, "s2", schema=2), "schema")

    def test_slug_が規則に合わなければ止める(self) -> None:
        self.assertStops(make_pack(self.tmp, "bad", slug="Bad'slug"), "slug")

    def test_hook_の形が崩れていたら止める(self) -> None:
        broken = {"claude": {"Stop": {"hooks": []}}, "codex": {}, "codexUnreachable": []}
        self.assertStops(make_pack(self.tmp, "broken", hooks=broken), "hooks.claude")

    def test_agent_の_path_が_pack_の外なら止める(self) -> None:
        agents = [{"name": "x", "description": "", "tools": "", "model": "", "path": "../x.md"}]
        self.assertStops(make_pack(self.tmp, "escape", agents=agents), "pack の外")

    def test_hooks_json_は読まない(self) -> None:
        pack = make_pack(self.tmp, hooks={"claude": {}, "codex": {}, "codexUnreachable": []})
        write_json(os.path.join(pack, "hooks", "hooks.json"), HOOKS_CLAUDE)
        r = run(pack, "hooks", "install", "--project", self.proj)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("入れる hook がありません", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".claude", "settings.local.json")))


class ClaudeHooksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.pack = make_pack(self.tmp)
        self.proj = os.path.join(self.tmp, "proj")
        self.settings = os.path.join(self.proj, ".claude", "settings.local.json")

    def hooks(self, action: str, pack: str | None = None) -> subprocess.CompletedProcess:
        # --settings は project の中の file だけを受ける (外なら止まる。WriteScopeTest)。
        return run(pack or self.pack, "hooks", action, "--project", self.proj, "--settings", self.settings)

    def test_既定の書き先は_project_の_settings_local(self) -> None:
        r = run(self.pack, "hooks", "install", "--project", self.proj)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(self.settings))
        other = os.path.join(self.tmp, "other")
        r = run(self.pack, "hooks", "install", env={"CLAUDE_PROJECT_DIR": other})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(other, ".claude", "settings.local.json")))

    def test_manifest_の_claude_の形のまま写す(self) -> None:
        self.assertEqual(self.hooks("install").returncode, 0)
        s = read(self.settings)
        pre = s["hooks"]["PreToolUse"]
        self.assertEqual((len(pre), pre[0]["matcher"], pre[0]["hooks"][0]["timeout"]), (1, "Bash", 5))
        stop = s["hooks"]["Stop"][0]
        self.assertNotIn("matcher", stop)
        self.assertIs(stop["hooks"][0]["async"], True)

    def test_何度入れても同じ結果(self) -> None:
        self.hooks("install")
        first = read(self.settings)
        r = self.hooks("install")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("前の 2 件は外しました", r.stdout)
        self.assertEqual(read(self.settings), first)

    def test_status_は入っているかと版の古さを_exit_で返す(self) -> None:
        r = self.hooks("status")
        self.assertEqual(r.returncode, 4, r.stdout)
        self.assertIn("入っていません", r.stdout)
        self.hooks("install")
        r = self.hooks("status")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("入っています (2 件)", r.stdout)
        edit_manifest(self.pack, hooks={"claude": {"Stop": HOOKS_CLAUDE["Stop"]}, "codex": {}, "codexUnreachable": []})
        r = self.hooks("status")
        self.assertEqual(r.returncode, 4, r.stdout)
        self.assertIn("古い版", r.stdout)

    def test_利用者の設定と別のプラグインの_hook_は残す(self) -> None:
        mine = {"permissions": {"allow": ["Bash(ls)"]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}
        write_json(self.settings, mine)
        other = make_pack(self.tmp, "other", slug="other")
        self.hooks("install", other)
        self.hooks("install")
        self.assertEqual(len(commands(read(self.settings))), 1 + 2 + 2)
        self.assertEqual(self.hooks("uninstall").returncode, 0)
        after = read(self.settings)
        self.assertEqual(after["permissions"], mine["permissions"])
        cmds = commands(after)
        self.assertIn("echo mine", cmds)
        self.assertEqual(sum("PLUGIN_MCP_HOOK='other'" in c for c in cmds), 2)
        self.assertFalse(any("PLUGIN_MCP_HOOK='sample'" in c for c in cmds))

    def test_外すと空の組_event_hooks_も消える(self) -> None:
        self.hooks("install")
        self.hooks("uninstall")
        self.assertEqual(read(self.settings), {})

    def test_読めない_settings_は書かずに_exit_2(self) -> None:
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w", encoding="utf-8") as f:
            f.write("{ 手で書きかけ")
        r = self.hooks("install")
        self.assertEqual(r.returncode, 2)
        self.assertIn("止めました", r.stderr)
        self.assertEqual(read_text(self.settings), "{ 手で書きかけ")
        write_json(self.settings, {"hooks": []})
        self.assertEqual(self.hooks("install").returncode, 2)

    def test_包んだ_command_は_pack_の場所を渡し_消えていたら何もしない(self) -> None:
        quoted = make_pack(self.tmp, "it's pack", slug="quoted")
        self.hooks("install", quoted)
        cmd = next(c for c in commands(read(self.settings)) if "printf" in c)
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_SKILL_DIR", "CLAUDE_PROJECT_DIR")}
        out = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True, env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout, f"{quoted}|{quoted}|x|x")
        shutil.rmtree(quoted)
        out = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True, env=env)
        self.assertEqual((out.returncode, out.stdout), (0, ""))

    def test_skill_の_dir_を指す_hook_には_CLAUDE_SKILL_DIR_を渡す(self) -> None:
        cmd = 'test -n "$CLAUDE_SKILL_DIR" && printf "%s" "$CLAUDE_SKILL_DIR" # ${CLAUDE_PLUGIN_ROOT}/skills/run-it/scripts/x.py'
        hooks = {"claude": {"Stop": [{"hooks": [{"type": "command", "command": cmd}]}]}, "codex": {}, "codexUnreachable": []}
        pack = make_pack(self.tmp, "skill-pack", slug="skilled", hooks=hooks)
        self.hooks("install", pack)
        wrapped = commands(read(self.settings))[0]
        out = subprocess.run(["sh", "-c", wrapped], capture_output=True, text=True)
        self.assertEqual(out.stdout, os.path.join(pack, "skills", "run-it"))

    def test_print_は書かない(self) -> None:
        r = self.hooks("print")
        self.assertEqual(r.returncode, 0, r.stderr)
        doc = json.loads(r.stdout)
        self.assertEqual((doc["client"], doc["target"]), ("claude", self.settings))
        self.assertEqual(sorted(doc["hooks"]), ["PreToolUse", "Stop"])
        self.assertFalse(os.path.exists(self.settings))


class CodexHooksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.pack = make_pack(self.tmp)
        self.proj = os.path.join(self.tmp, "proj")
        self.target = os.path.join(self.proj, ".codex", "hooks.json")

    def hooks(self, action: str) -> subprocess.CompletedProcess:
        return run(self.pack, "hooks", action, "--client", "codex", "--project", self.proj)

    def test_hooks_codex_を_project_の_codex_hooks_json_に入れる(self) -> None:
        r = self.hooks("install")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = read(self.target)
        self.assertEqual(list(s["hooks"]), ["PreToolUse"])
        self.assertEqual(s["hooks"]["PreToolUse"][0]["matcher"], "shell_command|exec_command|Bash")
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".claude")))

    def test_wrapper_は_CLAUDE_PROJECT_DIR_に_project_の根を渡す(self) -> None:
        self.hooks("install")
        cmd = commands(read(self.target))[0]
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        out = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True, env=env)
        self.assertEqual(out.stdout, f"{self.pack}|{self.pack}|x|{self.proj}")

    def test_install_status_print_は_hooks_での信頼と届かない_hook_を必ず言う(self) -> None:
        for action in ("install", "status"):
            r = self.hooks(action)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("/hooks", r.stdout)
            self.assertIn("信頼", r.stdout)
            self.assertIn("Codex で動かない hook (1 件", r.stdout)
            self.assertIn("Stop", r.stdout)
        doc = json.loads(self.hooks("print").stdout)
        self.assertEqual(doc["codexUnreachable"], UNREACHABLE)
        self.assertTrue(any("/hooks" in n for n in doc["notes"]))

    def test_値の用意できない_CLAUDE_変数を知らせる(self) -> None:
        edit_manifest(self.pack, hookEnv=["CLAUDE_PLUGIN_ROOT", "CLAUDE_ENV_FILE"])
        r = self.hooks("status")
        self.assertIn("CLAUDE_ENV_FILE", r.stdout)

    def test_project_を省くと_git_の根に入れる(self) -> None:
        os.makedirs(os.path.join(self.proj, ".git"))
        sub = os.path.join(self.proj, "a", "b")
        os.makedirs(sub)
        r = run(self.pack, "hooks", "install", "--client", "codex", cwd=sub)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(self.target))

    def test_外すと自分の_hook_だけが消える(self) -> None:
        write_json(self.target, {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}})
        self.hooks("install")
        self.hooks("uninstall")
        self.assertEqual(commands(read(self.target)), ["echo mine"])
        self.assertEqual(self.hooks("status").returncode, 4)


class AgentsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.pack = make_pack(self.tmp)
        self.proj = os.path.join(self.tmp, "proj")

    def agents(self, action: str, client: str) -> subprocess.CompletedProcess:
        return run(self.pack, "agents", action, "--client", client, "--project", self.proj)

    def file(self, client: str, name: str) -> str:
        return os.path.join(self.proj, f".{client}", "agents", f"{name}.{'md' if client == 'claude' else 'toml'}")

    def test_claude_は_md_を写し印と手元の_path_を足す(self) -> None:
        r = self.agents("install", "claude")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = read_text(self.file("claude", "helper"))
        self.assertTrue(text.startswith("---\n# PLUGIN_MCP_AGENT=sample\nname: helper\n"))
        self.assertIn("tools: Read, Bash\n---\n", text)
        self.assertIn(f"本文の ${{CLAUDE_PLUGIN_ROOT}}・${{PLUGIN_ROOT}} は {self.pack} です。", text)
        self.assertIn("# 手伝う担当", text)
        self.assertNotIn("CLAUDE_SKILL_DIR=", text)
        scoped = read_text(self.file("claude", "skill-checker"))
        self.assertTrue(scoped.startswith('---\n# PLUGIN_MCP_AGENT=sample\nname: "skill-checker"\n'))
        self.assertIn('model: "sonnet"', scoped)
        self.assertIn(f"CLAUDE_SKILL_DIR='{os.path.join(self.pack, 'skills', 'run-it')}'", scoped)

    def test_codex_は_toml_に_3_つの_key_だけを書く(self) -> None:
        r = self.agents("install", "codex")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("trusted", r.stdout)
        with open(self.file("codex", "skill-checker"), "rb") as f:
            doc = tomllib.load(f)
        self.assertEqual(sorted(doc), ["description", "developer_instructions", "name"])
        self.assertEqual(doc["name"], "skill_checker")
        self.assertIn("CLAUDE_SKILL_DIR", doc["developer_instructions"])
        self.assertIn("Codex では強制されません", doc["developer_instructions"])
        with open(self.file("codex", "helper"), "rb") as f:
            helper = tomllib.load(f)
        self.assertIn('C:\\path と """ も本文にあります', helper["developer_instructions"])
        self.assertNotIn("tools: Read", helper["developer_instructions"])
        self.assertTrue(read_text(self.file("codex", "helper")).startswith("# PLUGIN_MCP_AGENT=sample\n"))

    def test_status_と何度入れても同じ結果(self) -> None:
        for client in ("claude", "codex"):
            self.assertEqual(self.agents("status", client).returncode, 4)
            self.agents("install", client)
            first = read_text(self.file(client, "helper"))
            r = self.agents("install", client)
            self.assertIn("書いたのは 0 件", r.stdout)
            self.assertEqual(read_text(self.file(client, "helper")), first)
            r = self.agents("status", client)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("すべて入っています (2 件)", r.stdout)

    def test_同じ名前の利用者の_file_は上書きせずに_exit_3(self) -> None:
        for client in ("claude", "codex"):
            path = self.file(client, "helper")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("利用者が書いた定義\n")
            r = self.agents("install", client)
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
            self.assertIn("上書きしません", r.stderr)
            self.assertEqual(read_text(path), "利用者が書いた定義\n")
            self.assertFalse(os.path.exists(self.file(client, "skill-checker")))
            self.assertIn("同じ名前の別の file", self.agents("status", client).stdout)
            r = self.agents("uninstall", client)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(read_text(path), "利用者が書いた定義\n")

    def test_別の_plugin_が入れた同じ名前の_file_も上書きしない(self) -> None:
        other = make_pack(self.tmp, "other", slug="other")
        run(other, "agents", "install", "--client", "claude", "--project", self.proj)
        r = self.agents("install", "claude")
        self.assertEqual(r.returncode, 3)
        self.assertIn("plugin other が入れたもの", r.stderr)

    def test_外すのは自分の_file_だけで_版から消えた_agent_も外す(self) -> None:
        for client in ("claude", "codex"):
            self.agents("install", client)
            mine = os.path.join(self.proj, f".{client}", "agents", f"keep.{'md' if client == 'claude' else 'toml'}")
            with open(mine, "w", encoding="utf-8") as f:
                f.write("利用者の agent\n")
        edit_manifest(self.pack, agents=[MANIFEST["agents"][0]])
        for client in ("claude", "codex"):
            r = self.agents("status", client)
            self.assertEqual(r.returncode, 4)
            self.assertIn("今の版に無い", r.stdout)
            r = self.agents("install", client)
            self.assertIn("今の版に無い 1 件は外しました", r.stdout)
            self.assertFalse(os.path.exists(self.file(client, "skill-checker")))
            self.agents("uninstall", client)
            left = sorted(os.listdir(os.path.join(self.proj, f".{client}", "agents")))
            self.assertEqual(left, [f"keep.{'md' if client == 'claude' else 'toml'}"])


class WriteScopeTest(unittest.TestCase):
    """書き先は project の中だけ。HOME は必ず tmp の dir に差し替え、本物の ~/.claude と ~/.codex には触らない。"""

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.pack = make_pack(self.tmp)
        self.home = os.path.join(self.tmp, "home")
        self.proj = os.path.join(self.home, "work")
        self.outside = os.path.join(self.tmp, "outside")
        for d in (self.proj, self.outside):
            os.makedirs(d)
        self.env = {"HOME": self.home}

    def rt(self, *args: str, cwd: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
        return run(self.pack, *args, env={**self.env, **(env or {})}, cwd=cwd)

    def assertStopped(self, r: subprocess.CompletedProcess, *needles: str) -> None:
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("止めました", r.stderr)
        self.assertIn("何も書かずに", r.stderr)
        for n in needles:
            self.assertIn(n, r.stderr)

    def files_under(self, root: str) -> list[str]:
        return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs)

    def test_home_で動かすと_install_と_uninstall_は止まり何も書かない(self) -> None:
        for client in ("claude", "codex"):
            for area in ("hooks", "agents"):
                for action in ("install", "uninstall"):
                    r = self.rt(area, action, "--client", client, cwd=self.home)
                    self.assertStopped(r, "home の dir", "--project <dir>")
                r = self.rt(area, "install", "--client", client, "--project", self.home, cwd=self.proj)
                self.assertStopped(r, "home の dir")
        self.assertEqual(os.listdir(self.home), ["work"])
        self.assertEqual(self.files_under(self.proj), [])

    def test_home_でも_print_と_status_は止めずに注意を出す(self) -> None:
        for client in ("claude", "codex"):
            for area in ("hooks", "agents"):
                r = self.rt(area, "print", "--client", client, cwd=self.home)
                self.assertEqual(r.returncode, 0, r.stderr)
                json.loads(r.stdout)
                self.assertIn("注意: project が home の dir", r.stderr)
                r = self.rt(area, "status", "--client", client, cwd=self.home)
                self.assertEqual(r.returncode, 4, r.stdout)
                self.assertIn("注意: project が home の dir", r.stdout)
            r = self.rt("status", "--client", client, cwd=self.home)
            self.assertEqual(r.returncode, 4, r.stdout)
            lines = r.stdout.strip().splitlines()
            self.assertTrue(lines[1].startswith("注意: project が home の dir"), lines)
            self.assertTrue(lines[-1].startswith("未準備の項目があります"), lines)
        self.assertEqual(os.listdir(self.home), ["work"])

    def test_settings_に_project_の外や利用者全体の設定を渡すと止まる(self) -> None:
        elsewhere = os.path.join(self.outside, "settings.json")
        r = self.rt("hooks", "install", "--project", self.proj, "--settings", elsewhere)
        self.assertStopped(r, "project (", "の外です", "--settings には project の中の file")
        user_settings = os.path.join(self.home, ".claude", "settings.json")
        r = self.rt("hooks", "install", "--project", self.proj, "--settings", user_settings)
        self.assertStopped(r, "利用者全体の設定の dir")
        self.assertEqual(self.files_under(self.outside), [])
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude")))

    def test_symlink_で外へ逃がすと止まる(self) -> None:
        # project の .claude が外の dir を指す (hook の settings と subagent の dir の両方)。
        os.symlink(self.outside, os.path.join(self.proj, ".claude"))
        for area in ("hooks", "agents"):
            for action in ("install", "uninstall"):
                self.assertStopped(self.rt(area, action, "--project", self.proj), "実体は", "の外です")
        # project の .codex が ~/.codex を指す。
        user_codex = os.path.join(self.home, ".codex")
        os.makedirs(user_codex)
        os.symlink(user_codex, os.path.join(self.proj, ".codex"))
        for area in ("hooks", "agents"):
            self.assertStopped(self.rt(area, "install", "--client", "codex", "--project", self.proj), "利用者全体の設定の dir")
        # file だけが外を指す symlink も止まる (atomic_write は realpath に書く)。
        other = os.path.join(self.tmp, "other-proj")
        os.makedirs(os.path.join(other, ".claude"))
        target = os.path.join(self.outside, "settings.local.json")
        write_json(target, {})
        os.symlink(target, os.path.join(other, ".claude", "settings.local.json"))
        self.assertStopped(self.rt("hooks", "install", "--project", other), "の外です")
        self.assertEqual(read(target), {})
        self.assertEqual(self.files_under(self.outside), ["settings.local.json"])
        self.assertEqual(os.listdir(user_codex), [])

    def test_CODEX_HOME_と_CLAUDE_CONFIG_DIR_の中にも書かない(self) -> None:
        codex_home = os.path.join(self.tmp, "codex-home")
        os.makedirs(codex_home)
        os.symlink(codex_home, os.path.join(self.proj, ".codex"))
        r = self.rt("agents", "install", "--client", "codex", "--project", self.proj, env={"CODEX_HOME": codex_home})
        self.assertStopped(r, "利用者全体の設定の dir")
        claude_dir = os.path.join(self.tmp, "claude-config")
        r = self.rt(
            "hooks", "install", "--project", claude_dir, "--settings", os.path.join(claude_dir, "settings.json"),
            env={"CLAUDE_CONFIG_DIR": claude_dir},
        )
        self.assertStopped(r, "利用者全体の設定の dir")
        self.assertEqual(os.listdir(codex_home), [])
        self.assertFalse(os.path.exists(claude_dir))

    def test_正しい_project_なら今までどおり書けて外せる(self) -> None:
        for client in ("claude", "codex"):
            for area in ("hooks", "agents"):
                r = self.rt(area, "install", "--client", client, cwd=self.proj)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertNotIn("注意:", r.stdout + r.stderr)
            r = self.rt("status", "--client", client, cwd=self.proj)
            self.assertNotIn("注意:", r.stdout)
        self.assertEqual(
            self.files_under(self.proj),
            [
                ".claude/agents/helper.md",
                ".claude/agents/skill-checker.md",
                ".claude/settings.local.json",
                ".codex/agents/helper.toml",
                ".codex/agents/skill-checker.toml",
                ".codex/hooks.json",
            ],
        )
        self.assertEqual(os.listdir(self.home), ["work"])
        for client in ("claude", "codex"):
            for area in ("hooks", "agents"):
                self.assertEqual(self.rt(area, "uninstall", "--client", client, cwd=self.proj).returncode, 0)
        self.assertEqual(self.files_under(self.proj), [".claude/settings.local.json", ".codex/hooks.json"])


class SetupAndStatusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.proj = os.path.join(self.tmp, "proj")
        setup = [{"run": "touch made-by-setup", "needs": "touch", "cwd": "agents", "skippedScripts": []}]
        self.pack = make_pack(self.tmp, setup=setup)

    def test_setup_は_print_で見せ_run_で流し_印を残す(self) -> None:
        doc = json.loads(run(self.pack, "setup", "print").stdout)
        self.assertEqual(doc["setup"][0]["dir"], os.path.join(self.pack, "agents"))
        self.assertIn("--ignore-scripts", doc["note"])
        self.assertFalse(os.path.exists(os.path.join(self.pack, "agents", "made-by-setup")))
        self.assertEqual(run(self.pack, "setup", "status").returncode, 4)
        r = run(self.pack, "setup", "run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.pack, "agents", "made-by-setup")))
        self.assertEqual(run(self.pack, "setup", "status").returncode, 0)

    def test_setup_の道具が無ければ止める(self) -> None:
        edit_manifest(self.pack, setup=[{"run": "x", "needs": "no-such-tool-for-test", "cwd": ".", "skippedScripts": []}])
        r = run(self.pack, "setup", "run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no-such-tool-for-test", r.stderr)

    def test_status_は全部そろうまで_exit_4_で次の手を言う(self) -> None:
        for client in ("claude", "codex"):
            r = run(self.pack, "status", "--client", client, "--project", self.proj)
            self.assertEqual(r.returncode, 4, r.stdout)
            self.assertIn(f"setup print", r.stdout)
            self.assertIn(f"hooks install --client {client}", r.stdout)
            self.assertIn(f"agents install --client {client}", r.stdout)
            if client == "codex":
                self.assertIn("/hooks", r.stdout)
        run(self.pack, "setup", "run")
        for client in ("claude", "codex"):
            run(self.pack, "hooks", "install", "--client", client, "--project", self.proj)
            run(self.pack, "agents", "install", "--client", client, "--project", self.proj)
            r = run(self.pack, "status", "--client", client, "--project", self.proj)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("準備済みです", r.stdout)


if __name__ == "__main__":
    unittest.main()
