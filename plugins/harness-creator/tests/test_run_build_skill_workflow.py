"""ハーネスの単一入口が、実在する三モードと完了順序を公開する。"""

import json
from pathlib import Path
import re
from urllib.parse import unquote


SKILL = Path(__file__).resolve().parents[1] / "skills" / "run-build-skill"


def test_workflow_modes_resolve_without_legacy_phases():
    manifest = json.loads((SKILL / "workflow-manifest.json").read_text())
    assert manifest["schemaVersion"] == 2
    assert "phases" not in manifest
    assert manifest["artifact_delivery_contract"]["contract"] == "artifact-delivery-v1"
    modes = manifest["modes"]
    assert set(modes) == {"audit", "improve", "create"}
    for mode in modes.values():
        path, heading = mode["entrypoint"].split("#")
        assert f"## {heading}" in (SKILL / path).read_text().splitlines()
        assert mode["input"]
        assert mode["completion"]
        assert all(len(order) == 2 for order in mode["requires_before"])


def test_writes_follow_scope_and_authority():
    modes = json.loads((SKILL / "workflow-manifest.json").read_text())["modes"]
    assert ["適用範囲を確認する", "対象へ書き込む"] in modes["improve"]["requires_before"]
    assert ["入力・必要な承認を照合する", "生成または公開する"] in modes["create"]["requires_before"]
    assert all("書き込む" not in after for _, after in modes["audit"]["requires_before"])


def test_audit_references_resolve_by_heading():
    plugin = SKILL.parents[1]
    documents = [
        SKILL / "SKILL.md", SKILL / "examples/audit-report.md",
        plugin / "references/harness-calibration-canon.md",
        plugin / "skills/ref-cross-platform-runtime/references/runtime-portability.md",
    ]
    for document in documents:
        body = document.read_text(encoding="utf-8")
        for path, anchor in re.findall(r"\]\(([^():\s#]*)#([^()\s]+)\)", body):
            target = document.parent / unquote(path) if path else document
            assert target.suffix == ".md", (document, target, anchor)
            headings = re.findall(r"(?m)^#{1,6}\s+(.+)$", target.read_text(encoding="utf-8"))
            slugs = {re.sub(r"[^\w \-]", "", heading.lower()).replace(" ", "-") for heading in headings}
            assert unquote(anchor) in slugs, (document, target, anchor)
