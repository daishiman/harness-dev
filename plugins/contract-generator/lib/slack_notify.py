#!/usr/bin/env python3
# /// script
# name: slack_notify
# purpose: Slack Bot Token(Keychain)で chat.postMessage を送る。契約書下書き通知・PDF再共有に使う。
# inputs:
#   - config(slack_channel/slack_keychain_*) + メッセージ本文
# outputs:
#   - Slack投稿(返信ts) / 失敗時は例外を握り潰さず呼び出し側へ
# contexts: [C, E]
# network: true
# write-scope: slack
# dependencies: []
# requires-python: ">=3.11"
# ///
"""責務: Slack通知送信(Bot Token + chat.postMessage)。

claude.ai Slack MCP ではなく Bot Token を使う理由: cron/無人実行でも認証が切れず動くため
(Drive の Service Account と同じ Keychain+Script パターンに統一)。標準ライブラリ(urllib)のみ。
"""

import json
import re
import socket
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from slack_common import slack_token as _token
from slack_poll import _get

API = "https://slack.com/api/chat.postMessage"
UNKNOWN_POST_ERRORS = {"internal_error", "fatal_error", "request_timeout", "service_unavailable"}
SLACK_LINK = re.compile(r"<(https://[^<>|\s]+)(?:\|[^<>]*)?>|(?<!\S)(https://[^\s<>]+)")


class SlackRejected(RuntimeError):
    """Slack が投稿を受理しなかったと明示した場合。"""


def _same_pdf_reply(text, pdf_url):
    target = urlsplit(pdf_url)
    for match in SLACK_LINK.finditer(text if isinstance(text, str) else ""):
        try:
            link = urlsplit(match[1] or match[2])
        except ValueError:
            continue
        if (link.scheme, link.netloc, link.path) == (target.scheme, target.netloc, target.path):
            return True
    return False


def has_finalization_reply(cfg, thread_ts, pdf_url):
    """元通知を投稿した Bot の、同じ PDF への返信を探す。"""
    token = _token(cfg)
    params = {"channel": cfg["slack_channel"], "ts": thread_ts}
    bot_id = None
    reply_count = None
    seen_replies = set()
    visited = set()
    while True:
        response = _get("https://slack.com/api/conversations.replies", params, token)
        if response.get("ok") is not True:
            raise RuntimeError("Slack の確定済み返信を確認できません")
        messages = response.get("messages")
        if not isinstance(messages, list) or not all(
            isinstance(message, dict) and isinstance(message.get("ts"), str) and message["ts"] for message in messages
        ):
            raise RuntimeError("Slack の返信一覧の形式を確認できません")
        if "cursor" not in params:
            parent = next((message for message in messages if message.get("ts") == thread_ts), {})
            bot_id = parent.get("bot_id")
            reply_count = parent.get("reply_count")
            if not bot_id:
                raise RuntimeError("Slack の元通知を投稿した Bot を確認できません")
        if any(message.get("ts") != thread_ts and message.get("bot_id") == bot_id
               and _same_pdf_reply(message.get("text"), pdf_url) for message in messages):
            return True
        seen_replies.update(message["ts"] for message in messages if message["ts"] != thread_ts)
        cursor = (response.get("response_metadata") or {}).get("next_cursor")
        if not cursor:
            if response.get("has_more") or (type(reply_count) is int and len(seen_replies) < reply_count):
                raise RuntimeError("Slack の返信一覧に続きがありますが取得できません")
            return False
        if cursor in visited:
            raise RuntimeError("Slack の返信一覧が進みません")
        visited.add(cursor)
        params["cursor"] = cursor


def post(cfg, text, thread_ts=None, dry_run=False, *, token=None):
    """channel(cfg.slack_channel)へ text を投稿。thread_ts 指定でスレッド返信。

    returns 投稿メッセージの ts(承認ポーリングの突合キー)。dry_run 時は送信せず None。
    token 指定時は事前に取得した値を使う。
    """
    if dry_run:
        print(f"[slack_notify DRY] {text[:80]}")
        return None
    channel = cfg.get("slack_channel")
    if not channel:
        raise ValueError("config に slack_channel がありません(README Task 10)")
    payload = {"channel": channel, "text": text}
    if thread_ts:
        payload["thread_ts"] = thread_ts
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {token if token is not None else _token(cfg)}",
        },
    )
    try:
        response = urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise SlackRejected("Slack送信失敗: HTTP 429") from exc
        raise
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (socket.gaierror, ConnectionRefusedError)):
            raise SlackRejected("Slack との接続を開始できません") from exc
        raise
    with response as res:
        body = json.loads(res.read().decode("utf-8"))
    if body.get("ok") is not True:
        error = body.get("error")
        if body.get("ok") is False and isinstance(error, str) and error and error not in UNKNOWN_POST_ERRORS:
            raise SlackRejected(f"Slack送信失敗: {error}")
        raise RuntimeError(f"Slack の投稿結果を確認できません: {error}")
    return body.get("ts")


def build_draft_message(row, type_label, doc_url, ledger_url, no):
    """下書き通知の本文を組み立てる。

    この通知は「お知らせ」であり発火条件ではない。PDF確定の発火条件は
    利用者がエージェントとの会話で finalize を明示的に指示すること(pull 型)。Slack のリアクション/返信は
    承認ゲートではないため、文言でも Slack を発火条件として案内しない。
    """
    name = row.get("乙氏名・名称") or row.get("乙法人名・名称") or "(乙名未設定)"
    return (
        f"📄 業務委託契約書(下書き・要確認)を作成しました [{type_label}]\n"
        f"• 案件No: {no}  乙: {name}\n"
        f"• Docs(黄色=AI記入箇所・要確認): {doc_url}\n"
        f"• 管理台帳: {ledger_url}\n"
        "内容をご確認ください(このメッセージはお知らせです)。\n"
        "問題なければ、お使いの AI エージェントの会話で「確定して(PDF発行)」と指示すると、"
        "提出用PDF(黄色除去版)を生成しこのスレッドへ共有します。"
    )
