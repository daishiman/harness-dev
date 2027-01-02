#!/usr/bin/env python3
# /// script
# name: validate-intake-publish-ready
# purpose: skill-intake の Notion 公開が済んだことを、output dir の公開証跡ファイルだけで確かめる Gate 1 の fail-closed 検査 (Notion は呼ばない)。
# inputs:
#   - argv: --dir <output/<hint>> [--page-id <id|URL>] [--page-url <URL>]
#   - file: <dir>/notion-publish-result.json, notion-log.json, notion-url.txt, intake.json
# outputs:
#   - stdout: PASS 行 (page_id と url)
#   - stderr: 欠落・不一致の理由
#   - exit: 0=公開済み / 2=証跡の欠落・不正・不一致、または usage error
# requires-python: ">=3.9"
# dependencies: []
# contexts: [C, E]
# network: false
# write-scope: none
# ///
"""依頼に公開が含まれる作成で skill-intake の Notion 公開が済んだことを確かめる。

This is intentionally small and file-based so Gate 1 can fail closed without
calling Notion. It verifies the local publish evidence produced by
plugins/skill-intake/scripts/intake_publish_pipeline.py.

公開済みとみなすのは、notion-log.json の intake_sha256 が今の intake.json の SHA-256 と一致し、
result と log の published_input_sha256 (Notion へ送った bytes の SHA-256) が一致するときだけ。
digest を持たない過去の証跡は既定で止める (fail-closed)。警告で通すと、古い公開の証跡と後で変わった
intake.json を取り違えたまま作成へ進みうる。戻り方は skill-intake の同じページへの公開し直し
(update なので何度でも同じ結果になる) で、データを壊さない。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PAGE_ID = r"(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})"


def canonical_page_id(value: str | None) -> str:
    if not isinstance(value, str) or not value.strip():
        return ""
    try:
        parsed = urlparse(value.strip())
    except ValueError:
        return ""
    query = parse_qs(parsed.query)
    for key in ("p", "page_id"):
        for candidate in query.get(key, []):
            if re.fullmatch(PAGE_ID, candidate, re.IGNORECASE):
                return candidate.replace("-", "").lower()
    segment = parsed.path.rstrip("/").rsplit("/", 1)[-1]
    match = re.search(rf"(?:^|-)(?P<id>{PAGE_ID})\Z", segment, re.IGNORECASE)
    return match["id"].replace("-", "").lower() if match else ""


def read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


REPUBLISH = "re-publish with skill-intake (/intake-publish <hint>) to the same page"


def check_intake_digest(intake_sha256: str, result: dict, log: dict) -> str:
    """Return an error message unless the evidence binds to the current intake.json, else ''."""
    log_digest = log.get("intake_sha256")
    log_input = log.get("published_input_sha256")
    result_input = result.get("published_input_sha256")
    if not all(isinstance(value, str) and value for value in (log_digest, log_input, result_input)):
        return (
            "publish evidence has no intake.json SHA-256 (published before digests were recorded); "
            f"cannot tell whether the current intake.json is what was published, {REPUBLISH}"
        )
    if log_input != result_input:
        return (
            "published_input_sha256 differs between notion-publish-result.json and notion-log.json "
            f"(records of different publishes), {REPUBLISH}"
        )
    if log_digest != intake_sha256:
        return (
            f"intake.json changed after publish (notion-log.intake_sha256={log_digest}, "
            f"current={intake_sha256}), {REPUBLISH}, or finish run-intake-revise promotion"
        )
    return ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True, help="output/<hint> directory from skill-intake")
    parser.add_argument("--page-id", default="", help="expected Notion page id or URL")
    parser.add_argument("--page-url", default="", help="expected Notion page URL")
    args = parser.parse_args()

    out_dir = Path(args.dir)
    result_path = out_dir / "notion-publish-result.json"
    log_path = out_dir / "notion-log.json"
    url_path = out_dir / "notion-url.txt"
    intake_path = out_dir / "intake.json"

    missing = [str(p) for p in (intake_path, result_path, log_path, url_path) if not p.exists()]
    if missing:
        print(f"[validate-intake-publish-ready] missing publish evidence: {missing}", file=sys.stderr)
        return 2

    try:
        result = read_json(result_path)
        log = read_json(log_path)
        actual_url = url_path.read_text(encoding="utf-8").strip()
    except (ValueError, OSError) as exc:
        print(f"[validate-intake-publish-ready] invalid publish evidence: {exc}", file=sys.stderr)
        return 2

    if log.get("status") != "published":
        print(f"[validate-intake-publish-ready] notion-log status is {log.get('status')!r}, expected 'published'", file=sys.stderr)
        return 2
    if "exit_code" in log and (type(log["exit_code"]) is not int or log["exit_code"] != 0):
        print("[validate-intake-publish-ready] published log has a non-success exit_code", file=sys.stderr)
        return 2

    actual_page_id = canonical_page_id(result.get("page_id") or result.get("id") or log.get("page_id"))
    if not actual_page_id:
        print("[validate-intake-publish-ready] publish result has no page_id", file=sys.stderr)
        return 2

    if not actual_url.startswith("https://www.notion.so/") or not canonical_page_id(actual_url):
        print(f"[validate-intake-publish-ready] invalid notion-url.txt: {actual_url!r}", file=sys.stderr)
        return 2
    for field, value in (
        ("result.page_id", result.get("page_id")),
        ("result.id", result.get("id")),
        ("log.page_id", log.get("page_id")),
        ("result.url", result.get("url")),
        ("log.url", log.get("url")),
        ("notion-url.txt", actual_url),
    ):
        if value not in (None, "") and canonical_page_id(value) != actual_page_id:
            print(f"[validate-intake-publish-ready] page_id mismatch in {field}", file=sys.stderr)
            return 2

    try:
        # 照合する SHA-256 と中身を同じ bytes から作る。
        intake_bytes = intake_path.read_bytes()
        intake = json.loads(intake_bytes.decode("utf-8"))
        if not isinstance(intake, dict):
            raise ValueError(f"{intake_path} must contain a JSON object")
    except (ValueError, OSError) as exc:
        print(f"[validate-intake-publish-ready] invalid intake.json: {exc}", file=sys.stderr)
        return 2

    expected = [("--page-id", args.page_id), ("--page-url", args.page_url)]
    target = intake.get("notion_target")
    if isinstance(target, dict):
        target_ids = [
            (f"intake.notion_target.{key}", target.get(key)) for key in ("page_id", "page_url")
        ]
        if target.get("mode") == "update" and all(value in (None, "") for _, value in target_ids):
            print("[validate-intake-publish-ready] intake.notion_target update mode lacks page_id", file=sys.stderr)
            return 2
        expected.extend(target_ids)
    for field, value in expected:
        if value in (None, ""):
            continue
        expected_id = canonical_page_id(value)
        if not expected_id:
            print(
                f"[validate-intake-publish-ready] expected page id or URL is invalid in {field}", file=sys.stderr,
            )
            return 2
        if expected_id != actual_page_id:
            print(
                f"[validate-intake-publish-ready] page_id mismatch in {field}: does not match publish result "
                f"(expected={expected_id}, actual={actual_page_id})", file=sys.stderr,
            )
            return 2

    digest_error = check_intake_digest(hashlib.sha256(intake_bytes).hexdigest(), result, log)
    if digest_error:
        print(f"[validate-intake-publish-ready] {digest_error}", file=sys.stderr)
        return 2

    print(f"[validate-intake-publish-ready] PASS page_id={actual_page_id} url={actual_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
