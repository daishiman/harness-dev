#!/usr/bin/env python3
# /// script
# name: record-revision
# purpose: 生成した成果物の写しを取り、利用者が後から直した箇所を差分で返す。
# inputs:
#   - argv: --namespace SLUG [--state-dir DIR] baseline --artifact PATH [--key KEY] [--adopted ID,...] [--diff-sha256 SHA256]、または diff --artifact PATH [--key KEY]、または pending [--limit N]
#   - argv: --namespace SLUG [--state-dir DIR] retire-covered --artifact PATH --key KEY --diff-sha256 SHA256
# outputs:
#   - stdout: 写し、差分、または処理を待つ成果物の JSON
#   - exit: 0=処理結果あり、2=引数または状態の置き場の誤り
# contexts: [B, E]
# network: false
# write-scope: 既定の revisions/v1 または --state-dir の下の skill 別（namespace 別）ディレクトリ。
# dependencies: []
# requires-python: ">=3.10"
# ///
"""skill 別（namespace 別）に成果物の写しを取り、上限つきの差分を返す。

Git では .git の下が既定。サブコマンドの前に --state-dir <書ける場所> を
渡せば置き場を明示できる。workspace-write で学びを残したいときはこれを使う。
写しと差分の文は対象データとして扱う。
"""
from __future__ import annotations

import argparse
import contextlib
import difflib
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

MAX_FILES, MAX_BYTES, MAX_EXCERPT = 500, 8 * 1024**2, 12 * 1024
KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}")
EXCLUDED = {".git", "__pycache__", "node_modules"}


def git(directory, *args):
    try:
        result = subprocess.run(["git", "-C", str(directory), *args], capture_output=True,
                                encoding="utf-8", errors="replace", timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.rstrip("\n") if result.returncode == 0 else None


def project(start):
    root = Path(git(start, "rev-parse", "--show-toplevel") or start).resolve()
    common = git(root, "rev-parse", "--git-common-dir")
    base = Path(common) if common else Path(".harness")
    directory = "harness-creator/revisions/v1" if common else "revisions/v1"
    return root, root / base / directory


def artifact_path(root, relative, state):
    artifact = root / relative
    if not artifact.is_absolute() or Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValueError("成果物にはプロジェクト内のパスが必要")
    if artifact == root:
        raise ValueError("プロジェクトのルートそのものは成果物に指定できない")
    if any(part.lower() in EXCLUDED for part in Path(relative).parts[:-1]):
        raise ValueError(f"成果物のパスが除外ディレクトリ内にある: {relative}")
    if any(path.is_symlink() for path in (artifact, *artifact.parents)):
        raise ValueError(f"成果物のパスにシンボリックリンクがある: {relative}")
    if state.is_relative_to(artifact) or artifact.is_relative_to(state):
        raise ValueError("成果物と状態の置き場は互いの外に指定する")
    return artifact


def excluded(path):
    name = path.name.lower()
    return (name.startswith(".env") or name.endswith((".pem", ".key")) or "credentials" in name
            or name in {"auth.json", "settings.local.json"}
            or (name == "settings.json" and path.parent.name.lower() == ".claude"))


def artifact_files(artifact, warnings):
    def failed(error):
        raise error

    if not artifact.exists() or artifact.name.lower() in EXCLUDED:
        return
    if excluded(artifact):
        warnings.add(artifact.name)
        return
    if not artifact.is_dir():
        yield artifact, artifact.name
        return
    for directory, dirs, files in os.walk(artifact, onerror=failed):
        for name in sorted(dirs):
            path = Path(directory) / name
            if name.lower() in EXCLUDED or path.is_symlink() or excluded(path):
                dirs.remove(name)
                if name.lower() not in EXCLUDED:
                    warnings.add(path.relative_to(artifact).as_posix())
        dirs.sort()
        for name in sorted(files):
            if name.lower() not in EXCLUDED:
                path = Path(directory) / name
                yield path, path.relative_to(artifact).as_posix()


def scan(artifact, *, content=False):
    files, warnings, texts = {}, set(), {}
    capacity = MAX_BYTES
    for path, relative in artifact_files(artifact, warnings):
        info = path.lstat()
        if excluded(path) or not stat.S_ISREG(info.st_mode):
            warnings.add(relative)
            continue
        digest, size, data = hashlib.sha256(), 0, bytearray()
        within_cap = content and len(texts) < MAX_FILES and info.st_size <= capacity
        flags = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
                 | getattr(os, "O_BINARY", 0))
        with os.fdopen(os.open(path, flags), "rb") as handle:
            if not os.path.samestat(info, os.fstat(handle.fileno())):
                raise ValueError(f"読み込み時にファイルが置き換わった: {relative}")
            for block in iter(lambda: handle.read(64 * 1024), b""):
                digest.update(block)
                size += len(block)
                if within_cap and size <= capacity:
                    data.extend(block)
                else:
                    within_cap = False
        entry = files[relative] = {"path": relative, "sha256": digest.hexdigest(), "bytes": size}
        if not content:
            continue
        if not within_cap:
            warnings.add(relative)
            entry["limited"] = True
        else:
            try:
                if b"\0" in data:
                    continue
                data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            texts[relative] = bytes(data)
            capacity -= size
    return files, warnings, texts


@contextlib.contextmanager
def locked(state):
    with (state / ".lock").open("ab") as handle:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def read_manifest(state, key):
    path = state / key / "manifest.json"
    if not path.exists():
        return None
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest["key"] != key or not re.fullmatch(r"[0-9a-f]{32}", manifest["snapshot"]):
        raise ValueError(f"写しの記録が不正: {key}")
    return manifest


def manifests(state, *, skip_key=None):
    for directory in sorted(state.iterdir()):
        key = directory.name
        if key == skip_key or not KEY.fullmatch(key) or directory.is_symlink():
            continue
        manifest = read_manifest(state, key)
        if manifest is not None:
            yield manifest


def same_path(left, right):
    if os.fspath(left) == os.fspath(right):
        return True
    try:
        return os.path.samefile(left, right)
    except (FileNotFoundError, NotADirectoryError):
        # 実体を比べられないパスは、NFC と casefold で表記をそろえて比べる。
        # 大文字小文字を区別する環境でも、誤判定は改訂を止める重複側に倒す。
        return unicodedata.normalize("NFC", str(left)).casefold() == unicodedata.normalize("NFC", str(right)).casefold()


def covers(outer, inner):
    return same_path(outer, inner) or any(same_path(outer, parent) for parent in inner.parents)


def snapshot_changed(manifest, files, missing):
    old = {entry["path"]: entry["sha256"] for entry in manifest["files"]}
    return manifest["missing"] != missing or old != {name: item["sha256"] for name, item in files.items()}


def baseline(root, state, artifact, relative, key, adopted, previous, expected_digest):
    overlaps = []
    for existing in manifests(state, skip_key=key):
        existing_path = artifact_path(root, existing["artifact"], state)
        if covers(existing_path, artifact) or covers(artifact, existing_path):
            overlaps.append(f"key={existing['key']} path={existing['artifact']}")
    if overlaps:
        raise ValueError("既存の写しと成果物の範囲が重なる: " + ", ".join(overlaps))
    missing = not artifact.exists()
    if missing and previous is None:
        return {"status": "missing", "key": key, "warnings": []}
    files, warnings, texts = scan(artifact, content=True)
    if previous is not None and (expected_digest is not None or snapshot_changed(previous, files, missing)):
        if expected_digest is None:
            raise ValueError("既存の写しに未確認の差分がある。diff を確認し --diff-sha256 を渡す")
        reviewed = diff(root, state, artifact, previous, current=(files, warnings, texts, missing))
        if reviewed["diff_sha256"] != expected_digest:
            raise ValueError("更新対象の差分が変わった。diff を取り直す")
    snapshot = state / key / "snapshot"
    snapshot.mkdir(parents=True, exist_ok=True)
    version = uuid4().hex
    manifest = {
        "key": key, "artifact": relative, "created_at": datetime.now(timezone.utc).isoformat(),
        "commit": git(root, "rev-parse", "HEAD"), "adopted": adopted,
        "files": [files[name] for name in sorted(files)], "warnings": sorted(warnings),
        "snapshot": version, "missing": missing,
    }
    # 写しを先に完成させ、manifest の置き換えで作成済みの世代を公開する。
    with tempfile.TemporaryDirectory(dir=snapshot) as staging:
        staged = Path(staging)
        for name, data in texts.items():
            path = staged / "files" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (staged / "files").mkdir(exist_ok=True)
        (staged / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        (staged / "files").replace(snapshot / version)
        (staged / "manifest.json").replace(snapshot.parent / "manifest.json")
    for old in snapshot.iterdir():
        if old.name != version and old.is_dir() and not (snapshot.parent / f"retired-{old.name}.json").exists():
            shutil.rmtree(old)
    return {"status": "missing" if missing else "ok", **manifest}


def diff(root, state, artifact, manifest, *, current=None):
    result = {"status": "no_baseline", "files": [], "excerpt": "", "truncated": False,
              "diff_sha256": hashlib.sha256().hexdigest(), "commits": [], "adopted": [],
              "baseline_created_at": None, "warnings": []}
    if manifest is None:
        return result
    result.update(adopted=manifest["adopted"], baseline_created_at=manifest["created_at"])
    old = {entry["path"]: entry for entry in manifest["files"]}
    if current is None:
        new, warnings, texts = scan(artifact, content=True)
        missing = not artifact.exists()
    else:
        new, warnings, texts, missing = current
    snapshot = state / manifest["key"] / "snapshot" / manifest["snapshot"]
    digest, excerpt, total = hashlib.sha256(), bytearray(), 0
    if bool(manifest["missing"]) != missing:
        digest.update(b"artifact: missing\n" if missing else b"artifact: restored\n")
    for name in sorted(old.keys() | new.keys()):
        before, after = old.get(name, {}), new.get(name, {})
        if before.get("sha256") == after.get("sha256"):
            continue
        old_copy = snapshot / name
        text_available = (not before or old_copy.is_file()) and (not after or name in texts)
        if text_available:
            left = old_copy.read_bytes().decode("utf-8").splitlines(keepends=True) if before else []
            right = texts[name].decode("utf-8").splitlines(keepends=True) if after else []
        if not text_available or left == right:
            text_available = False
            left, right = ([f"sha256 {entry['sha256']}\n"] if entry else [] for entry in (before, after))
        label = json.dumps(name, ensure_ascii=False) if any(c in name for c in "\n\t\r") else name
        added = removed = 0
        for index, line in enumerate(difflib.unified_diff(
                left, right, "a/" + label if before else "/dev/null", "b/" + label if after else "/dev/null")):
            added += text_available and index > 1 and line.startswith("+")
            removed += text_available and index > 1 and line.startswith("-")
            if not line.endswith("\n"):
                line += "\n\\ No newline at end of file\n"
            encoded = line.encode("utf-8")
            digest.update(encoded)
            total += len(encoded)
            excerpt.extend(encoded[:MAX_EXCERPT - len(excerpt)])
        result["files"].append({"path": name, "status": "modified" if before and after else
                                "added" if after else "removed", "added": added, "removed": removed})
        result["truncated"] |= bool(before.get("limited") or after.get("limited"))
    changed = bool(result["files"]) or bool(manifest["missing"]) != missing
    if manifest["commit"]:
        commits = git(root, "--literal-pathspecs", "log", "--format=%s", "-n20",
                      f"{manifest['commit']}..HEAD", "--", manifest["artifact"])
        result["commits"] = commits.split("\n") if commits else []
    result.update(status="missing" if missing else "changed" if changed else "unchanged",
                  excerpt=excerpt.decode("utf-8", errors="ignore"), diff_sha256=digest.hexdigest(),
                  truncated=result["truncated"] or total > MAX_EXCERPT,
                  warnings=sorted(warnings | set(manifest["warnings"])))
    return result


def retire_covered(root, state, artifact, previous, expected_digest):
    if previous is None:
        raise ValueError("退避する写しがない")
    if not any(covers(artifact_path(root, existing["artifact"], state), artifact)
               for existing in manifests(state, skip_key=previous["key"])):
        raise ValueError("退避には、旧い写しを覆う外側の写しが必要")
    reviewed = diff(root, state, artifact, previous)
    if reviewed["diff_sha256"] != expected_digest:
        raise ValueError("退避対象の差分が変わった。diff を取り直す")
    directory = state / previous["key"]
    archive = directory / f"retired-{previous['snapshot']}.json"
    (directory / "manifest.json").rename(archive)
    return {"status": "retired", "key": previous["key"], "artifact": previous["artifact"],
            "archive": str(archive)}


def pending(root, state, limit):
    results = []
    active = list(manifests(state))
    paths = {item["key"]: artifact_path(root, item["artifact"], state) for item in active}
    outermost = []
    overlaps = []
    for manifest in sorted(active, key=lambda item: (len(paths[item["key"]].parts),
                                                      item["created_at"], item["key"])):
        path = paths[manifest["key"]]
        outer = next((entry for entry in outermost if covers(paths[entry["key"]], path)), None)
        if outer is not None:
            overlaps.append({
                "outer": {"key": outer["key"], "artifact": outer["artifact"]},
                "inner": {"key": manifest["key"], "artifact": manifest["artifact"]},
            })
        else:
            outermost.append(manifest)

    for manifest in active:
        artifact = paths[manifest["key"]]
        files, warnings, _ = scan(artifact)
        missing = not artifact.exists()
        if snapshot_changed(manifest, files, missing):
            results.append({"key": manifest["key"], "artifact": manifest["artifact"],
                            "status": "missing" if missing else "changed",
                            "baseline_created_at": manifest["created_at"],
                            "warnings": sorted(warnings | set(manifest["warnings"]))})
    # 旧版で入れ子に採った写しは、同時に変更が出たとき外側の key を優先する。
    distinct = []
    for entry in sorted(results, key=lambda item: (len(Path(item["artifact"]).parts),
                                                   item["baseline_created_at"], item["key"])):
        path = paths[entry["key"]]
        if any(covers(paths[outer["key"]], path) for outer in distinct):
            continue
        distinct.append(entry)
    distinct.sort(key=lambda entry: (entry["baseline_created_at"], entry["key"]))
    result = {"pending": distinct[:limit], "remaining": max(0, len(distinct) - limit)}
    if overlaps:
        result["legacy_overlaps"] = overlaps
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--state-dir", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("baseline", "diff"):
        command = commands.add_parser(name)
        command.add_argument("--artifact", type=Path, required=True)
        command.add_argument("--key")
        if name == "baseline":
            command.add_argument("--adopted", default="")
            command.add_argument("--diff-sha256", help="確認した差分の diff_sha256。変更のある写しの更新に必要")
    retire = commands.add_parser("retire-covered", help="確認済みの内側の写しを退避する")
    retire.add_argument("--artifact", type=Path, required=True)
    retire.add_argument("--key", required=True)
    retire.add_argument("--diff-sha256", required=True)
    commands.add_parser("pending").add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    try:
        if not KEY.fullmatch(args.namespace):
            raise ValueError("--namespace は英数字で始まる 1〜80 文字の英数字・ハイフン・アンダースコアで指定する")
        root, default_state = project(Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve())
        state = (args.state_dir or default_state).expanduser().resolve() / args.namespace
        if state.is_symlink():
            raise ValueError(f"名前空間の置き場にシンボリックリンクがある: {state}")
        if args.command == "pending":
            if args.limit < 1:
                raise ValueError("--limit は 1 以上が必要")
            result = {"pending": [], "remaining": 0}
            if state.exists():
                with locked(state):
                    result = pending(root, state, args.limit)
        else:
            path = Path(os.path.abspath(args.artifact.expanduser()))
            if not path.is_relative_to(root):
                raise ValueError(f"成果物はプロジェクト内に指定する: {path}")
            relative = path.relative_to(root).as_posix()
            artifact = artifact_path(root, relative, state)
            slug = re.sub(r"[^a-z0-9]+", "-", path.name.lower()).strip("-")[:48] or "artifact"
            key = args.key if args.key is not None else f"{slug}-{hashlib.sha256(relative.encode()).hexdigest()[:12]}"
            if not KEY.fullmatch(key) or (state / key).is_symlink():
                raise ValueError("写しの key が不正")
            if args.command == "diff" and not state.exists():
                result = diff(root, state, artifact, None)
            else:
                state.mkdir(parents=True, exist_ok=True)
                with locked(state):
                    previous = read_manifest(state, key)
                    if previous is not None and previous["artifact"] != relative:
                        raise ValueError(f"key は別の成果物に使われている: {key}")
                    if args.command == "baseline":
                        adopted = list(dict.fromkeys(item.strip() for item in args.adopted.split(",") if item.strip()))
                        result = baseline(root, state, artifact, relative, key, adopted, previous, args.diff_sha256)
                    elif args.command == "retire-covered":
                        result = retire_covered(root, state, artifact, previous, args.diff_sha256)
                    else:
                        result = diff(root, state, artifact, previous)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.exit(2, f"処理できない: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
