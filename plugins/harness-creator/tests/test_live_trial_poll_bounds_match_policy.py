"""live-trial-poll.py の既定の打切り秒が convergence-policy.json と揃っていることを検証する。

正本は run-elegant-review/references/convergence-policy.json の
loop_bounds.trial_acceptance (stall_limit_s / hard_cap_s)。poll script は単体で
動くように同じ値を env 既定として持つので、正本だけを変えると script が古い秒で
打ち切り続ける。その食い違いをここで落とす。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
POLICY = PLUGIN / "skills" / "run-build-skill" / "references" / "convergence-policy.json"
POLL = PLUGIN / "skills" / "run-build-skill" / "scripts" / "live-trial-poll.py"


def _policy() -> dict:
    data = json.loads(POLICY.read_text(encoding="utf-8"))
    return data["loop_bounds"]["trial_acceptance"]["params"]


def _env_default(source: str, name: str) -> int:
    found = re.findall(rf'os\.environ\.get\("{name}",\s*"(\d+)"\)', source)
    assert len(found) == 1, f"{name} の env 既定が 1 箇所に定まらない: {found}"
    return int(found[0])


def test_env_defaults_match_policy() -> None:
    params = _policy()
    source = POLL.read_text(encoding="utf-8")
    assert _env_default(source, "STALL_LIMIT") == params["stall_limit_s"]
    assert _env_default(source, "HARD_CAP") == params["hard_cap_s"]


def test_comments_quote_the_same_seconds() -> None:
    """script 冒頭の使い方と正本への注記も同じ秒を書いている。"""
    params = _policy()
    source = POLL.read_text(encoding="utf-8")
    stall, cap = params["stall_limit_s"], params["hard_cap_s"]
    assert f"STALL_LIMIT({stall})" in source
    assert f"HARD_CAP({cap}," in source
    assert f"stall_limit_s={stall} / hard_cap_s={cap}" in source
    assert f"既定 {stall}/{cap} の正本" in source
