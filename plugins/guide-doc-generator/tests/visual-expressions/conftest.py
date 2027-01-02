"""実表示のテストが使うブラウザを 1 か所で開く。

playwright の Python パッケージが入っていても、driver (同梱の node) やブラウザ本体が
無い環境がある。そのとき sync_playwright() は FileNotFoundError で落ち、表示の不具合ではなく
環境の欠けがテスト失敗として出てしまう。欠けているものを理由に書いて skip し、
ブラウザがある環境 (HANDOUT_BROWSER で指定してもよい) でだけ実表示を確かめる。
"""
import os
from pathlib import Path

import pytest


def _missing_driver():
    """driver の node が無ければそのパスを返す。起動を試すと終了時に未回収の例外が残るので先に見る。"""
    try:
        from playwright._impl._driver import compute_driver_executable
    except ImportError:  # 内部の配置が変わった版では起動時の例外に任せる
        return None
    node = compute_driver_executable()[0]
    return None if Path(node).is_file() else node


@pytest.fixture(scope="session")
def chromium():
    sync_api = pytest.importorskip("playwright.sync_api")
    missing = _missing_driver()
    if missing:
        pytest.skip(f"playwright の driver がありません ({missing})。`playwright install` 済みの環境で実行してください")
    try:
        manager = sync_api.sync_playwright().start()
    except FileNotFoundError as error:
        pytest.skip(f"playwright の driver がありません ({error.filename})。`playwright install` 済みの環境で実行してください")
    try:
        options = {"headless": True}
        if os.environ.get("HANDOUT_BROWSER"):
            options["executable_path"] = os.environ["HANDOUT_BROWSER"]
        elif not Path(manager.chromium.executable_path).is_file():
            pytest.skip("表示確認用ブラウザがありません。HANDOUT_BROWSER に実在ブラウザを指定してください")
        browser = manager.chromium.launch(**options)
        yield browser
        browser.close()
    finally:
        manager.stop()
