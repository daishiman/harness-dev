"""反復 3 の写しと、変えたファイルの機械的な一覧 (orchestrator 用)。

使い方:
  python3 -I snap.py <repo> tar <out.tar.gz> [--write]   services/plugin-mcp の写し (除外つき)
  python3 -I snap.py <repo> list <out.json>               sha256 の一覧
  python3 -I snap.py <repo> diff <before.json> <plan.json> 一覧と今を比べ、変えたファイルを担当の範囲で振り分ける
除外: node_modules・dist・build・.wrangler・.pytest_cache・__pycache__・.artifact-delivery (鍵を含む)・.claude (handoff)・.dev.vars*
"""
import hashlib, json, os, pathlib, sys, tarfile, time
repo = pathlib.Path(sys.argv[1]); mode = sys.argv[2]
SVC = "services/plugin-mcp"
SKIP_DIRS = {"node_modules", "dist", "build", ".wrangler", ".pytest_cache", "__pycache__", ".artifact-delivery"}
TRACKED_TOPS = ("plugins/harness-creator", "scripts", ".github", "tests")


def svc_files():
    base = repo / SVC
    for root, dirs, files in os.walk(base):
        r = pathlib.Path(root).relative_to(base)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (str(r) == "." and d == ".claude"))
        for fn in sorted(files):
            if fn.startswith(".dev.vars") or fn == ".DS_Store":
                continue
            yield f"{SVC}/{fn}" if str(r) == "." else f"{SVC}/{(r / fn).as_posix()}"


def tracked_files():
    for top in TRACKED_TOPS:
        for root, dirs, files in os.walk(repo / top):
            dirs[:] = sorted(d for d in dirs if d not in {"__pycache__", ".pytest_cache", "node_modules", ".artifact-delivery"})
            for fn in sorted(files):
                if fn != ".DS_Store":
                    yield (pathlib.Path(root) / fn).relative_to(repo).as_posix()


def listing():
    return {p: hashlib.sha256((repo / p).read_bytes()).hexdigest() for p in [*svc_files(), *tracked_files()]}


if mode == "tar":
    out = pathlib.Path(sys.argv[3]); svc = list(svc_files())
    print("files", len(svc), "bytes", sum((repo / p).stat().st_size for p in svc))
    if "--write" in sys.argv:
        with tarfile.open(out, "w:gz") as t:
            for p in svc:
                t.add(repo / p, arcname=p, recursive=False)
        print("tar", out.name, out.stat().st_size)
elif mode == "list":
    out = pathlib.Path(sys.argv[3]); sha = listing()
    out.write_text(json.dumps({"taken_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "files": sha}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print("listed", len(sha))
elif mode == "diff":
    before = json.loads(pathlib.Path(sys.argv[3]).read_text(encoding="utf-8"))["files"]
    plan = json.loads(pathlib.Path(sys.argv[4]).read_text(encoding="utf-8"))
    now = listing()
    changed = sorted(p for p in now if p in before and now[p] != before[p])
    added = sorted(set(now) - set(before)); removed = sorted(set(before) - set(now))
    scopes = []
    for e in plan["executors"]:
        for s in e["write_scope"]:
            scopes.append((s.split(" ")[0], e["lane"]))
    def lane_of(p):
        hit = sorted({lane for pre, lane in scopes if p == pre or (pre.endswith("/") and p.startswith(pre))})
        return hit or ["(範囲外)"]
    rows = [{"path": p, "kind": k, "lanes": lane_of(p)} for k, ps in (("changed", changed), ("added", added), ("removed", removed)) for p in ps]
    print(json.dumps({"changed": len(changed), "added": len(added), "removed": len(removed),
                      "out_of_scope": [r["path"] for r in rows if r["lanes"] == ["(範囲外)"]], "rows": rows}, ensure_ascii=False, indent=1))
