#!/usr/bin/env python3
# retired-hook: since=2026-12-16 replaced_by=scripts/manage-antigravity-hooks.py
import os
import subprocess
import sys
from pathlib import Path

target = (Path(__file__).resolve().parent / "manage-antigravity-hooks.py").resolve()
argv = [sys.executable, "-I", str(target), *sys.argv[1:]]
if sys.platform == "win32":
    raise SystemExit(subprocess.run(argv, check=False).returncode)
os.execv(sys.executable, argv)
