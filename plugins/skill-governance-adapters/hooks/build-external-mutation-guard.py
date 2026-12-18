# retired-hook: since=2026-12-16 replaced_by=scripts/build-external-mutation-guard.py
import os
import subprocess
import sys
from pathlib import Path

target = (Path(__file__).resolve().parent / "../scripts/build-external-mutation-guard.py").resolve()
argv = [sys.executable, "-I", str(target), *sys.argv[1:]]
if sys.platform == "win32":
    raise SystemExit(subprocess.run(argv, check=False).returncode)
os.execv(sys.executable, argv)
