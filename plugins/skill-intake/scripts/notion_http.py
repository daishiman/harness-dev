#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: notion_http
# purpose: 共通の認証と API バージョンで Notion への HTTP を扱う
# inputs: API 操作、ページや DB の識別子と認証設定
# outputs: HTTP 応答または接続エラー
# contexts: [C, E]
# network: true
# write-scope: 呼び出し元が指定した Notion リソース
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""Notion REST API v1 への薄い wrapper。Notion-Version / Authorization を1箇所に閉じ込める。

token 解決順: 引数 > notion_config (per-repo .notion-config.json の
keychain_service/account 尊重) > keychain_get_secret 既定。
CI / dry-run で `INTAKE_ALLOW_ENV_TOKEN=1` を明示した場合のみ `NOTION_TOKEN` env を許容。
"""

import http.client
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notion_config  # config/token SSOT loader (本 plugin に同梱。harness-creator 版と byte 一致を lint 検証)
from keychain_get_secret import get_secret, KeychainError
from tenant_runtime import TenantConfigError

NOTION_VERSION = os.environ.get('INTAKE_NOTION_VERSION', '2022-06-28')
BASE = 'https://api.notion.com/v1'


def _resolve_token():
    """per-repo config (Keychain via cfg.keychain_service/account) > legacy; env token only by opt-in."""
    if os.environ.get('NOTION_TOKEN') and os.environ.get('INTAKE_ALLOW_ENV_TOKEN') == '1':
        return os.environ['NOTION_TOKEN']
    cfg = read_notion_config(notion_config.load_config)
    if cfg:
        tok = notion_config.get_token(cfg)
        if tok:
            return tok
    return get_secret()


class NotionHttpError(Exception):
    """Notion に届かない、または拒まれた失敗。

    exit_code は呼び出し側へ渡す終了コード。テナント設定の不備は 2、Keychain の取得失敗と
    HTTP 401 は 44、その他の通信失敗は 1。"""

    def __init__(self, message, status=None, body=None, exit_code=None):
        super().__init__(message)
        self.status = status
        self.body = body
        self.exit_code = exit_code if exit_code is not None else (44 if status == 401 else 1)


def read_notion_config(reader):
    """Notion の設定を読む際のファイル・形式エラーを共通の終了コードにする。"""
    try:
        return reader()
    except (OSError, ValueError, TypeError) as e:
        raise NotionHttpError(f'Notion の設定ファイルを読み込めない: {e}', exit_code=2) from e


def resolve_token():
    """接続検査と API 呼び出しに、同じ認証の診断と終了コードを返す。"""
    try:
        return _resolve_token()
    except TenantConfigError as e:
        raise NotionHttpError(f'Notion の利用テナントの設定を確認してください: {e}', exit_code=2) from e
    except KeychainError as e:
        raise NotionHttpError(f'Notion の token を取得できない: {e}', exit_code=e.exit_code) from e


def notion_fetch(path, method='GET', body=None, token=None, *, content_type=None):
    t = token or resolve_token()
    headers = {
        'Authorization': f'Bearer {t}',
        'Notion-Version': NOTION_VERSION,
    }
    data = None
    if body is not None:
        headers['Content-Type'] = content_type or 'application/json'
        data = body if content_type else json.dumps(body, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(f'{BASE}{path}', data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            raw_response = resp.read()
            status = resp.status
    except urllib.error.HTTPError as e:
        text = e.read().decode('utf-8', errors='replace') if hasattr(e, 'read') else ''
        status = e.code
        try:
            j = json.loads(text) if text else {}
        except Exception:
            j = {'raw': text}
        msg = f"Notion {method} {path} -> HTTP {status} {j.get('code', '')} {j.get('message', '')}".strip()
        raise NotionHttpError(msg, status=status, body=j)
    except (OSError, http.client.HTTPException) as e:
        raise NotionHttpError(f"Notion {method} {path} に接続できない: {e}") from e
    try:
        text = raw_response.decode('utf-8')
    except UnicodeDecodeError as e:
        raise NotionHttpError(
            f"Notion {method} {path} の応答を UTF-8 で読めない (先頭 80 バイトまで: {raw_response[:80]!r})"
        ) from e
    try:
        j = json.loads(text) if text else {}
    except Exception:
        j = {'raw': text}
    if status >= 400:
        msg = f"Notion {method} {path} -> HTTP {status}"
        raise NotionHttpError(msg, status=status, body=j)
    return j


def get_database(database_id, **opts):
    return notion_fetch(f'/databases/{database_id}', **opts)


def get_me(**opts):
    return notion_fetch('/users/me', **opts)
