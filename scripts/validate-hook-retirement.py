#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""基準 ref が配布したフックのパスと退役ファイルの保持期間を検査する。"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import shlex
import stat
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

RETENTION_DAYS = 30
ANTIGRAVITY_CONFIG = ".antigravity-plugin/hooks.json"
ANTIGRAVITY_BRIDGE = "scripts/antigravity-hook-bridge.py"
HOOK_CONFIGS = {"hooks/hooks.json", "hooks/codex-hooks.json", "codex/hooks.json", "hooks.json", ANTIGRAVITY_CONFIG}
PLUGIN_ROOT = re.compile(r"^(?:\$\{PLUGIN_ROOT:-\$\{CLAUDE_PLUGIN_ROOT\}\}|\$\{(?:CLAUDE_)?PLUGIN_ROOT\}|\$(?:CLAUDE_)?PLUGIN_ROOT)/")
SCRIPT_TOKEN = re.compile(r"\.(?:py|sh|bash|zsh|[cm]?js|ts|ps1|bat|cmd|rb|pl|php|lua)(?![\w.-])", re.I)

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


PROJECTION_BOUNDARIES = (b"# BEGIN hook-retirement parser\n", b"# END hook-retirement parser\n")
PARSER_DEFINITION = "^[ \t]*def[ \t]+(parse_tombstone|has_retired_hook_marker|is_retired_hook)[ \t]*\\("
MARKER_CANDIDATE = re.compile(rb"\A(?:\xef\xbb\xbf)?(?:#![^\n]*\n)?#[ \t]*retired-hook")


def git_bytes(*args: str, root: Path | None = None, no_match: bool = False) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, check=False,
    )
    if result.returncode != 0 and not (no_match and result.returncode == 1):
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip() or f"git {args[0]} に失敗しました")
    return result.stdout


def git(*args: str, root: Path | None = None, no_match: bool = False) -> str:
    return git_bytes(*args, root=root, no_match=no_match).decode("utf-8")


def projection_parts(source: bytes) -> tuple[bytes, bytes, bytes]:
    begin, end = PROJECTION_BOUNDARIES
    before, start, remainder = source.partition(begin)
    block, stop, after = remainder.partition(end)
    if not start or not stop or begin in remainder or end in before or end in after:
        raise ValueError("退役判定の投影範囲を一つ指定してください")
    return before, start + block + stop, after


def projection_paths(root: Path) -> list[Path]:
    """作業ツリーから判定の定義と投影範囲を探す。"""
    candidates = git(
        "grep", "--untracked", "-l", "-z", "-E",
        "-e", PARSER_DEFINITION, "-e", "^# BEGIN hook-retirement parser$",
        "-e", r"""["']# retired-hook: since=\(""",
        "--", "*.py", root=root, no_match=True,
    )
    canonical = Path(__file__).resolve()
    return sorted({root / item for item in candidates.split("\0") if item and root / item != canonical})


def sync_projections(root: Path, *, check_only: bool) -> tuple[int, list[str]]:
    """検出した単独配布スクリプトの判定部分を正本と照合・同期する。"""
    canonical = Path(__file__).resolve()
    _, expected, _ = projection_parts(canonical.read_bytes())
    count = 0
    updates = []
    errors = []
    implementation = re.compile(
        rb"^[ \t]*def[ \t]+(?:parse_tombstone|has_retired_hook_marker|is_retired_hook)\s*\(",
        re.MULTILINE,
    )
    for path in projection_paths(root):
        relative = path.relative_to(root)
        try:
            before, block, after = projection_parts(path.read_bytes())
            if implementation.search(before + after):
                raise ValueError("投影範囲の外に退役判定の定義があります")
        except (OSError, ValueError) as exc:
            errors.append(f"{relative}: {exc}")
            continue
        count += 1
        if block != expected:
            if check_only:
                errors.append(f"{relative}: 退役判定が正本と一致しません")
            else:
                updates.append((path, before + expected + after))
    if not count:
        errors.append("退役判定の投影先が見つかりません")
    if not errors:
        for path, source in updates:
            path.write_bytes(source)
    return count, errors


class PluginFiles:
    def __init__(self, ref: str | None, root: Path):
        self.root = root
        self.ref = None if ref is None else git(
            "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}", root=root,
        ).strip()
        self.modes: dict[str, str] = {}
        if self.ref:
            for entry in git("ls-tree", "-rz", self.ref, "--", "plugins/", root=root).split("\0"):
                if entry:
                    header, path = entry.split("\t", 1)
                    self.modes[path] = header.split()[0]
        else:
            options = ("--cached", "--others", "--exclude-standard")
            for path in set(git("ls-files", "-z", *options, "--", "plugins/", root=root).split("\0")) - {""}:
                try:
                    info = (root / path).lstat()
                except FileNotFoundError:
                    continue
                if stat.S_ISLNK(info.st_mode):
                    self.modes[path] = "120000"
                elif stat.S_ISREG(info.st_mode):
                    self.modes[path] = "100755" if info.st_mode & stat.S_IXUSR else "100644"

    def exists(self, path: str) -> bool:
        return self.modes.get(path) in {"100644", "100755"}

    def read_bytes(self, path: str) -> bytes:
        if not self.exists(path):
            raise ValueError(f"{path}: 通常ファイルを読み取れません")
        if self.ref:
            return git_bytes("show", f"{self.ref}:{path}", root=self.root)
        return (self.root / path).read_bytes()

    def read(self, path: str) -> str:
        return self.read_bytes(path).decode("utf-8")

    def marked_paths(self) -> set[str]:
        options = () if self.ref else ("--untracked",)
        revision = (self.ref,) if self.ref else ()
        matches = git(
            "grep", *options, "-a", "-l", "-z", "-F", "retired-hook",
            *revision, "--", "plugins/*.py", "plugins/*.sh", root=self.root, no_match=True,
        )
        candidates = {path.split(":", 1)[1] if self.ref else path for path in matches.split("\0") if path}
        return {path for path in candidates if self.exists(path) and MARKER_CANDIDATE.match(self.read_bytes(path))}

    def retirement_started(self, path: str, today: date) -> datetime:
        if git("rev-parse", "--is-shallow-repository", root=self.root).strip() != "false":
            raise ValueError("退役ファイルを削除するには基準 ref の完全な Git 履歴が必要です")
        # 基準側の第一親をたどり、ブランチ内での作成日ではなく基準側へ入った時点を取る。
        history = git(
            "log", "--first-parent", "--no-renames", "--no-show-signature", "--format=%H %ct", self.ref, "--", path,
            root=self.root,
        )
        started = None
        for record in history.splitlines():
            commit, timestamp = record.split()
            entry = git("ls-tree", "-z", commit, "--", path, root=self.root)
            if not entry.startswith(("100644 ", "100755 ")):
                break
            source = git_bytes("show", f"{commit}:{path}", root=self.root)
            try:
                parse_tombstone(path, source.decode("utf-8"), today)
            except ValueError:
                break
            started = datetime.fromtimestamp(int(timestamp), timezone.utc)
        if started is None:
            raise ValueError("基準 ref の履歴で退役開始を確認できません")
        return started


def commands(node):
    if isinstance(node, dict):
        if isinstance(node.get("command"), str):
            yield node["command"]
        for value in node.values():
            yield from commands(value)
    elif isinstance(node, list):
        for value in node:
            yield from commands(value)


def hook_references(tree: PluginFiles) -> set[str]:
    paths = set()
    found_config = False
    for config in sorted(tree.modes):
        prefix = config.split("/", 2)
        if len(prefix) != 3 or prefix[2] not in HOOK_CONFIGS:
            continue
        found_config = True
        try:
            manifest = json.loads(tree.read(config))
        except UnicodeDecodeError as exc:
            raise ValueError(f"{config}: hook 設定を UTF-8 として読み取れません") from exc
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"{config}: hook 設定の JSON を解析できません ({exc.lineno} 行 {exc.colno} 列。{exc.msg})"
            ) from exc
        if not isinstance(manifest, dict):
            raise ValueError(f"{config}: hook 設定が JSON object ではありません")
        for command in commands(manifest):
            try:
                tokens = shlex.shlex(command, posix=True, punctuation_chars=True)
                tokens.whitespace_split = True
                tokens.commenters = ""
                for token in tokens:
                    if not SCRIPT_TOKEN.search(token):
                        continue
                    match = PLUGIN_ROOT.match(token)
                    local = token[match.end():] if match else token.removeprefix("./")
                    if not valid_script(local):
                        raise ValueError(f"hook script をプラグイン内の .py/.sh パスとして解釈できません ({token})")
                    plugin = prefix[1]
                    if prefix[2] == ANTIGRAVITY_CONFIG and local == ANTIGRAVITY_BRIDGE:
                        # 配布時に harness-creator の正本を各パッケージに同梱する。
                        plugin = "harness-creator"
                    paths.add(f"plugins/{plugin}/{local}")
            except ValueError as exc:
                raise ValueError(f"{config}: {exc}。command: {command}") from exc
    if not found_config:
        raise ValueError(f"{tree.ref or '作業ツリー'}: hook 設定が見つかりません")
    return paths


def check(base: PluginFiles, head: PluginFiles, now: datetime) -> list[str]:
    today = retirement_date(now)
    old_refs = hook_references(base)
    new_refs = hook_references(head)
    old_marked, new_marked = base.marked_paths(), head.marked_paths()
    errors = []

    for path in sorted(new_refs):
        if not head.exists(path) or path in new_marked:
            errors.append(f"{path}: 現行 hook は実行するスクリプトを参照してください")

    for path in sorted((old_refs - new_refs) | old_marked | new_marked):
        try:
            retired = parse_tombstone(path, base.read(path), today)[0] if path in old_marked else None
            if not head.exists(path):
                # シンボリックリンクなどで置き換わった場合は削除として扱わない。
                if retired is None or path in head.modes:
                    raise ValueError(f"旧パスの退役ファイルを {RETENTION_DAYS} 日間残してください")
                started = base.retirement_started(path, today)
                if now - started < timedelta(days=RETENTION_DAYS):
                    raise ValueError(f"基準 ref での退役開始 ({started.isoformat()}) から {RETENTION_DAYS} 日間残してください")
                continue

            source = head.read(path)
            since, target = parse_tombstone(path, source, today)
            if retired is not None and since != retired:
                raise ValueError("既存の退役日を変更できません")
            if base.modes.get(path) == "100755" and head.modes.get(path) != "100755":
                raise ValueError("旧パスの実行権限を引き継いでください")
            if head.modes.get(path) == "100755" and not source.startswith("#!"):
                raise ValueError("実行可能な退役ファイルには shebang が必要です")
            if target != "none":
                replacement = "/".join(path.split("/", 2)[:2] + [target])
                if not head.exists(replacement) or replacement in new_marked:
                    raise ValueError(f"転送先を実行するスクリプトがありません ({replacement})")
                if path.endswith(".sh") and head.modes[replacement] != "100755":
                    raise ValueError(f"転送先に実行権限がありません ({replacement})")
        except UnicodeDecodeError:
            errors.append(f"{path}: 退役ファイルを UTF-8 として読み取れません")
        except ValueError as exc:
            errors.append(f"{path}: {exc}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main", help="配布済み hook を読む基準 ref")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--head", default="HEAD", help="検査対象の ref")
    target.add_argument("--worktree", action="store_true", help="作業ツリーの未コミットの変更も検査する")
    projection = parser.add_mutually_exclusive_group()
    projection.add_argument("--check-projections", action="store_true", help="配布先の退役判定を正本と照合する")
    projection.add_argument("--sync-projections", action="store_true", help="配布先の退役判定を正本から更新する")
    args = parser.parse_args()

    try:
        root = Path(git("rev-parse", "--show-toplevel").strip())
        if args.check_projections or args.sync_projections:
            count, errors = sync_projections(root, check_only=args.check_projections)
            message = f"退役判定の投影 {count} 本が正本と一致しました"
        else:
            base = PluginFiles(args.base, root)
            head = PluginFiles(None if args.worktree else args.head, root)
            errors = check(base, head, datetime.now(timezone.utc))
            message = "hook の参照と退役ファイルの検査に合格しました"
    except (OSError, ValueError) as exc:
        print(f"hook の退役検査を実行できません: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
