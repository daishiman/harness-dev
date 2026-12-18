#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: intake_publish_pipeline
# purpose: 描画と公開前検査を通った成果物を Notion へ公開
# inputs: intake.json、アセットの manifest、公開先と実行モード
# outputs: 描画結果、検査結果、公開記録
# contexts: [C, E]
# network: true
# write-scope: 成果物ディレクトリと指定された Notion ページ
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""render → quality_gate → publish を単一 entry に統合する orchestrator。"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def _canonical_id(value):
    sys.path.insert(0, str(SCRIPT_DIR))
    try:
        import notion_config as _nc
        return _nc.canonical_notion_id(value) or ''
    except Exception:
        compact = ''.join(ch for ch in str(value or '').lower() if ch in '0123456789abcdef')
        return compact if len(compact) == 32 else ''


def _read_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _render_source(intake_path):
    """Notion ブロックの render と fidelity guard に渡す context のパスを返す。

    公開用の投影 (publication / legacy_publication) を持つ intake.json は、それ自体を
    render と fidelity guard に渡す (検証済みの validation と digest をそこで照合する)。
    build-intake-json.py が書いた v2 の intake.json (sections の形で投影を持たない) は
    render_notion_page.py が受ける intake-final-schema.json の形ではない。--intake がその
    intake.json で、同じディレクトリに Phase 9 が組み立てた context.json があれば、それを
    render の入力にする。それ以外 (改訂候補の context-revision-<rev>.json や、承認済み bytes の
    一時的な写し) は --intake のファイル自体が context なので、そのまま使う。quality_gate と
    publish は常に --intake のファイルを読む。
    """
    path = Path(intake_path)
    if path.name == 'intake.json':
        try:
            data = _read_json(path)
        except (OSError, ValueError):
            return intake_path
        if isinstance(data, dict) and ('publication' in data or 'legacy_publication' in data):
            return intake_path
        sibling = path.with_name('context.json')
        if sibling.is_file():
            return str(sibling)
    return intake_path


def _write_repaired_result(result_path, page_id, page_url):
    payload = {
        'page_id': page_id,
        'url': page_url or '',
        'mode': 'update',
        'repaired_from_explicit_target': True,
        'published_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
    }
    with open(result_path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


def _write_log(
    log_path, url_path, status, exit_code, stage, page_id='', url='', mode='',
    publish_event_id='', published_input_sha256='',
):
    """notion-log.json を書く (成否に関わらず)。

    published_input_sha256 は publish が Notion へ送った --intake の bytes の SHA-256 で、後から
    変えない。intake_sha256 は、この公開が表している output_dir/intake.json の SHA-256 で、公開の
    時点では同じ値にする。run-intake-revise の昇格 (promote-revision.py) が intake.json を作り直した
    ときだけ、新しい intake.json の値に結び直す。公開に至らなかった log では両方とも空にする。
    照合する側は intake_sha256 が今の intake.json と一致しない証跡を公開済みとみなさない。"""
    try:
        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        # notion-url.txt は成功 URL 確定時のみ書く。失敗時に空ファイルを残すと
        # 初回翻訳ゲート (_has_publish_artifact) が恒久 False 化し、初回 publish の
        # 一時失敗が exit 51 デッドエンドになるため (retry で自動回復させる)。
        if url:
            with open(url_path, 'w', encoding='utf-8') as f:
                f.write(url + '\n')
        with open(log_path, 'w', encoding='utf-8') as f:
            json.dump({
                'status': status,
                'exit_code': exit_code,
                'stage': stage,
                'page_id': page_id,
                'url': url,
                'mode': mode,
                'publish_event_id': publish_event_id,
                'published_input_sha256': published_input_sha256,
                'intake_sha256': published_input_sha256,
                'logged_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
            }, f, ensure_ascii=False, indent=2)
            f.write('\n')
        return True
    except Exception as e:
        sys.stderr.write(f'[pipeline] notion-url/log write error: {e}\n')
        return False


def _has_publish_artifact(result_path, url_path):
    """過去 publish 成功の痕跡を内容ベースで判定する (初回翻訳ゲートの再公開判定)。

    空 notion-url.txt / page_id 無し result (失敗残置) は痕跡とみなさない
    (初回 publish が一度失敗しても再実行で初回翻訳経路が回復する)。
    読取り不能なファイルは不明状態として True (fail-closed: create 翻訳を無効化) に倒す。
    """
    if os.path.exists(url_path):
        try:
            with open(url_path, 'r', encoding='utf-8') as f:
                if f.read().strip():
                    return True
        except Exception:
            return True
    if os.path.exists(result_path):
        try:
            data = _read_json(result_path)
            if isinstance(data, dict) and (data.get('page_id') or data.get('id')):
                return True
        except Exception:
            return True
    return False


def run(label, script, args, capture_stdout_to=None):
    sys.stderr.write(f'[pipeline] {label}: python3 {script.name} {" ".join(args)}\n')
    cmd = [sys.executable, str(script), *args]
    if capture_stdout_to:
        r = subprocess.run(cmd, stdout=subprocess.PIPE)
        if r.returncode == 0:
            try:
                with open(capture_stdout_to, 'wb') as f:
                    f.write(r.stdout)
            except Exception as e:
                sys.stderr.write(f'[pipeline] write blocks error: {e}\n')
                return 2
        else:
            sys.stderr.buffer.write(r.stdout)
        return r.returncode
    r = subprocess.run(cmd)
    return r.returncode if r.returncode is not None else 1


def invoke_notification(receipt_path, hint):
    """Call the receipt-gated notifier once; notification is non-fatal to publish."""
    notifier = SCRIPT_DIR / 'post_publish_notify.py'
    if not notifier.is_file():
        return {'status': 'skipped_not_installed'}
    try:
        proc = subprocess.run(
            [sys.executable, str(notifier), '--receipt', str(receipt_path), '--hint', str(hint)],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        sys.stderr.write(f'[pipeline] publish notification warning: {type(exc).__name__}\n')
        return {'status': 'delivery_failed'}
    diagnostic = (proc.stderr or '').strip()
    if diagnostic:
        sys.stderr.write(f'[pipeline] publish notification: {diagnostic[:1000]}\n')
    return {'status': 'completed' if proc.returncode == 0 else 'delivery_failed'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--intake', required=False)
    parser.add_argument('--intake-sha256', help='承認済み改訂 JSON の SHA-256')
    parser.add_argument('--intake-markdown', help='承認済み改訂 Markdown')
    parser.add_argument('--manifest')
    parser.add_argument('--blocks-out', dest='blocks_out')
    parser.add_argument('--gate-out', dest='gate_out')
    parser.add_argument('--database-id', dest='database_id')
    parser.add_argument('--revise', dest='revise', action='store_true',
                        help='既存ページの PATCH 更新を強制 (create 禁止。--page-id/--page-url 必須)')
    parser.add_argument('--page-id', dest='page_id',
                        help='更新対象の Notion ページ ID を明示指定 (指定ページへの確実な出力)')
    parser.add_argument('--page-url', dest='page_url',
                        help='更新対象の Notion ページ URL (page_id を自動抽出)')
    parser.add_argument('--allow-create', dest='allow_create', action='store_true',
                        help='明示された初回作成だけ許可する。既定は create 禁止')
    parser.add_argument('--skip-assets', dest='skip_assets', action='store_true',
                        help='verify_notion_assets の All-or-Nothing 検査を skip する (CI/テスト専用。通常運用では使わない)')
    parser.add_argument('--dry-run', dest='dry_run', action='store_true')
    parser.add_argument('--rollback-out', help='既存ページ更新の復元結果を書き出す JSON')
    args = parser.parse_args()

    if not args.intake:
        sys.stderr.write('--intake is required\n')
        return 2
    intake_path = os.path.abspath(args.intake)
    if not os.path.exists(intake_path):
        sys.stderr.write(f'intake not found: {intake_path}\n')
        return 2

    out_dir = os.path.dirname(intake_path)
    if args.intake_markdown and (not args.revise or not args.intake_sha256):
        print('--intake-markdown には --revise と承認済み JSON の SHA-256 が必要です', file=sys.stderr)
        return 2
    if not args.revise or (not args.intake_sha256 and not args.rollback_out):
        return publish_pipeline(args, intake_path, out_dir)
    if not args.intake_sha256 and args.dry_run:
        return publish_pipeline(args, intake_path, out_dir)
    try:
        source = Path(intake_path).read_bytes()
    except OSError as exc:
        print(f'改訂入力を読み取れません: {exc}', file=sys.stderr)
        return 2
    if args.intake_sha256 != hashlib.sha256(source).hexdigest():
        print('承認済み改訂 JSON の SHA-256 が必要です。入力が変わった場合は変更内容を再確認してください。', file=sys.stderr)
        return 2
    candidate_markdown = None
    if args.intake_markdown:
        try:
            approved_input = json.loads(source)
            candidate_markdown = Path(args.intake_markdown).read_bytes()
            projection = approved_input.get('publication') or approved_input.get('legacy_publication')
            # Markdown を照らせない候補 (context の候補など) に --intake-markdown を付けたら、照らさずに使わず止める。
            if not isinstance(projection, dict):
                raise ValueError('承認済み JSON に publication が無いので Markdown を照らせません '
                                 '(--intake-markdown は公開写しの候補にだけ付ける)')
            if projection.get('markdown_sha256') != hashlib.sha256(candidate_markdown).hexdigest():
                raise ValueError('承認済み JSON に記録した Markdown の SHA-256 と一致しません')
        except (OSError, ValueError, KeyError, AttributeError) as exc:
            print(f'改訂 Markdown を検証できません: {exc}', file=sys.stderr)
            return 2
    with tempfile.TemporaryDirectory(prefix='approved-intake-') as directory:
        staged_input = Path(directory) / 'intake.json'
        staged_blocks = Path(directory) / 'notion-blocks.json'
        staged_input.write_bytes(source)
        staged_markdown = Path(directory) / 'intake.md'
        if candidate_markdown is not None:
            staged_markdown.write_bytes(candidate_markdown)
        status = publish_pipeline(args, str(staged_input), out_dir, blocks_override=str(staged_blocks),
                                  markdown_override=staged_markdown if candidate_markdown is not None else None)
        if staged_blocks.is_file():
            destination = Path(args.blocks_out or os.path.join(out_dir, 'notion-blocks.json'))
            shutil.copyfile(staged_blocks, destination)
        if status == 0 and not args.dry_run:
            published_path = Path(out_dir) / f'intake-published-{args.intake_sha256}.json'
            with tempfile.NamedTemporaryFile(dir=out_dir, delete=False) as file:
                pending = Path(file.name)
                try:
                    file.write(source)
                    file.flush()
                    os.fsync(file.fileno())
                    os.replace(pending, published_path)
                finally:
                    pending.unlink(missing_ok=True)
            print(json.dumps({"intake_published_path": str(published_path), "intake_sha256": args.intake_sha256}))
        return status


def publish_pipeline(args, intake_path, out_dir, blocks_override=None, markdown_override=None):
    blocks_path = os.path.abspath(blocks_override or args.blocks_out or os.path.join(out_dir, 'notion-blocks.json'))
    gate_path = os.path.abspath(args.gate_out) if args.gate_out else None
    # publish 結果の永続先 (page_id idempotency-key)。gate の page_id 一貫性検査でも参照するため前倒し定義。
    result_path = os.path.join(out_dir, 'notion-publish-result.json')
    url_path = os.path.join(out_dir, 'notion-url.txt')
    log_path = os.path.join(out_dir, 'notion-log.json')
    # 公開する入力の SHA-256。publish に期待値として渡し、publish が読んだ bytes と同じであることを
    # 確かめさせる (段の途中で入力が変わったら Notion に触れずに止まる)。
    try:
        input_sha256 = hashlib.sha256(Path(intake_path).read_bytes()).hexdigest()
    except OSError as exc:
        sys.stderr.write(f'intake を読み取れません: {exc}\n')
        _write_log(log_path, url_path, 'failed', 2, 'read_intake')
        return 2

    # revise 時の出力先 page_id を解決 (明示 --page-id 最優先)。gate の page_id 一貫性検査の期待値に使う。
    # publish と同一の抽出関数を再利用し、解決結果が publish 側と完全一致することを保証する。
    sys.path.insert(0, str(SCRIPT_DIR))
    from publish_notion_page import _extract_page_id_from_url
    revise_page_id = None
    if args.page_id:
        revise_page_id = _extract_page_id_from_url(args.page_id)
    elif args.page_url:
        revise_page_id = _extract_page_id_from_url(args.page_url)
    # 初回 publish の一本化 (workflow-manifest P10 委譲): --revise でなく明示 target も無い初回
    # (notion-url.txt の有効 URL / notion-publish-result.json の page_id とも不在) は、
    # intake.json の notion_target (mode=create-explicit かつ allow_create=true) を
    # --allow-create 相当へ翻訳して publish へ伝搬する。判定は内容ベース
    # (_has_publish_artifact): 失敗残置の空ファイルでは再公開扱いにせず、再実行で本経路が回復する。
    if (not args.revise and not revise_page_id and not args.allow_create
            and not _has_publish_artifact(result_path, url_path)):
        try:
            notion_target = (_read_json(intake_path) or {}).get('notion_target') or {}
        except Exception:
            notion_target = {}
        if (isinstance(notion_target, dict)
                and notion_target.get('mode') == 'create-explicit'
                and notion_target.get('allow_create') is True):
            args.allow_create = True
            sys.stderr.write(
                '[pipeline] first publish: intake.json notion_target '
                '(mode=create-explicit, allow_create=true) を --allow-create へ翻訳\n'
            )
    if not args.revise and not revise_page_id and not args.allow_create:
        sys.stderr.write(
            'target page is required. create fallback is disabled by default '
            '(pass --page-id/--page-url with --revise, or explicit --allow-create for first-time create).\n'
        )
        _write_log(log_path, url_path, 'failed', 51, 'target_resolution')
        return 51
    if args.revise and not revise_page_id and not os.path.exists(result_path):
        sys.stderr.write('--revise 指定だが page_id を解決できない '
                         '(--page-id / --page-url / 既存 notion-publish-result.json のいずれも無し)。'
                         'create を禁止し停止します。\n')
        _write_log(log_path, url_path, 'failed', 51, 'target_resolution')
        return 51
    if args.revise and revise_page_id and os.path.exists(result_path):
        try:
            current_result = _read_json(result_path)
            current_page_id = current_result.get('page_id') or current_result.get('id')
            if current_page_id and _canonical_id(current_page_id) != _canonical_id(revise_page_id):
                sys.stderr.write(
                    f'notion-publish-result.json page_id mismatch '
                    f'(current={current_page_id}, requested={revise_page_id}). '
                    '別ページ化を防ぐため停止します。\n'
                )
                _write_log(log_path, url_path, 'failed', 51, 'target_mismatch',
                           page_id=current_page_id, url=current_result.get('url') or '')
                return 51
        except Exception as e:
            # 明示 page_id/page_url がある場合は、それを正として破損 result を復旧する。
            # これにより「破損 result があるため指定ページ更新もできない」状態を解消する。
            sys.stderr.write(
                f'[pipeline] repairing unreadable notion-publish-result.json '
                f'from explicit target ({e})\n'
            )
            try:
                _write_repaired_result(result_path, revise_page_id, args.page_url or '')
            except Exception as write_error:
                sys.stderr.write(f'[pipeline] result repair failed: {write_error}\n')
                _write_log(log_path, url_path, 'failed', 2, 'result_repair')
                return 2

    # All-or-Nothing: assets 検査は常時実行 (--manifest 未指定時は out_dir 既定の
    # notion-manifest.json を自動解決)。skip は明示 --skip-assets (CI/テスト専用) のみ。
    if not args.skip_assets:
        manifest_path = os.path.abspath(args.manifest) if args.manifest \
            else os.path.join(out_dir, 'notion-manifest.json')
        try:
            has_bound_visuals = "publication" in _read_json(intake_path)
        except (OSError, ValueError, TypeError):
            has_bound_visuals = False
        if not has_bound_visuals or args.manifest:
            if not os.path.exists(manifest_path):
                sys.stderr.write(f'manifest not found: {manifest_path}\n')
                _write_log(log_path, url_path, 'failed', 2, 'manifest_missing')
                return 2
            assets_status = run('verify_assets', SCRIPT_DIR / 'verify_notion_assets.py', [manifest_path])
            if assets_status != 0:
                sys.stderr.write(f'[pipeline] verify_assets failed (exit {assets_status})\n')
                _write_log(log_path, url_path, 'failed', assets_status, 'verify_assets')
                return assets_status

    # Step 1: render
    # render の出力先は常に --out (= blocks_path)。manifest は参考入力であり、
    # blocks で上書き破壊しない (確定バグ: 旧コードは位置引数3つを渡し manifest を破壊していた)。
    render_script = SCRIPT_DIR / 'render_notion_page.py'
    render_context = _render_source(intake_path)
    render_argv = ['--ctx', render_context, '--out', blocks_path]
    if args.manifest:
        render_argv += ['--manifest', os.path.abspath(args.manifest)]
    render_status = run('render', render_script, render_argv)
    if render_status != 0:
        sys.stderr.write(f'[pipeline] render failed (exit {render_status})\n')
        _write_log(log_path, url_path, 'failed', render_status, 'render')
        return render_status

    # Step 1.5: fidelity guard
    # Notion へ mutation する前に、指定フォーマットとの粒度差分を必須検査する。
    fidelity_script = (
        SCRIPT_DIR.parent / 'skills' / 'assign-notion-fidelity-evaluator'
        / 'scripts' / 'validate-notion-fidelity.py'
    )
    fidelity_argv = [render_context, '--out-dir', out_dir, '--blocks', blocks_path]
    if markdown_override:
        fidelity_argv += ['--markdown', str(markdown_override)]
    fidelity_status = run('fidelity_guard', fidelity_script, fidelity_argv)
    if fidelity_status != 0:
        sys.stderr.write(f'[pipeline] fidelity_guard failed (exit {fidelity_status})\n')
        _write_log(log_path, url_path, 'failed', 2, 'fidelity_guard')
        return 2

    # Step 2: quality_gate
    # --database-id を gate にも渡し、指定 DB と解決 DB の一致を publish 前に検査する
    # (db_match。渡さないと check_db_match が skip され別DB出力を検出できない)。
    gate_argv = ['--intake', intake_path, '--blocks', blocks_path]
    if args.database_id:
        gate_argv += ['--database-id', args.database_id]
    # page_id 一貫性検査 (再公開で別ページに化けない=orphan 防止) を実効化。
    # result ファイルが既存の場合のみ、その page_id が期待値 (revise_page_id) と一致するか検証する。
    # result 不在は「矛盾そのものが無い」状態であり、明示 page_id を信頼して update に進む
    # (正当な初回 revise をブロックしない。fail-closed の厳格さは矛盾検出に限定)。
    if args.revise and revise_page_id and os.path.exists(result_path):
        gate_argv += ['--result-path', result_path, '--prev-page-id', revise_page_id]
    if gate_path:
        gate_argv += ['--out', gate_path]
    gate_status = run('quality_gate', SCRIPT_DIR / 'quality_gate.py', gate_argv)
    if gate_status != 0:
        sys.stderr.write(f'[pipeline] quality_gate failed (exit {gate_status})\n')
        _write_log(log_path, url_path, 'failed', gate_status, 'quality_gate')
        return gate_status

    # Step 3: publish (stdout に publish 結果 JSON を出すので捕捉して result ファイルへ書き戻す)
    pub_argv = ['--intake', intake_path, '--blocks', blocks_path,
                '--result-out', result_path, '--artifact-dir', out_dir,
                '--expect-intake-sha256', input_sha256]
    if args.database_id:
        pub_argv += ['--database-id', args.database_id]
    # 出力先 page_id を publish へ伝搬 (指定ページへの確実な出力)。
    if args.page_id:
        pub_argv += ['--page-id', args.page_id]
    if args.page_url:
        pub_argv += ['--page-url', args.page_url]
    if args.revise:
        pub_argv.append('--require-update')  # create 禁止 (同一ページ更新の保証)
        pub_argv += ['--rollback-out', os.path.abspath(args.rollback_out or os.path.join(out_dir, 'notion-rollback.json'))]
    elif args.allow_create:
        pub_argv.append('--allow-create')
    if args.dry_run:
        pub_argv.append('--dry-run')
    cmd = [sys.executable, str(SCRIPT_DIR / 'publish_notion_page.py'), *pub_argv]
    sys.stderr.write(f'[pipeline] publish: python3 publish_notion_page.py {" ".join(pub_argv)}\n')
    proc = subprocess.run(cmd, stdout=subprocess.PIPE)
    pub_status = proc.returncode if proc.returncode is not None else 1
    stdout_text = proc.stdout.decode('utf-8', errors='replace') if proc.stdout else ''
    sys.stderr.write(stdout_text)

    # silent-fail 禁止: 成否に関わらず notion-log.json を書く
    # (republish-contract.md 不変条件 4 / SKILL.md 完了チェック #2,#3)。
    # notion-url.txt は成功 URL 確定時のみ書く (_write_log 内で判定。初回失敗の retry 回復性)。
    result = {}
    try:
        result = json.loads(stdout_text) if stdout_text.strip() else {}
    except Exception:
        result = {}
    page_url = result.get('url') or ''
    status = 'published' if (pub_status == 0 and page_url) else 'failed'
    publish_event_id = uuid.uuid4().hex if (status == 'published' and not args.dry_run) else ''
    receipt_written = False
    if not args.dry_run:
        receipt_written = _write_log(
            log_path, url_path, status, pub_status, 'publish',
            page_id=result.get('id') or result.get('page_id') or '',
            url=page_url,
            mode=result.get('mode') or '',
            publish_event_id=publish_event_id,
            # publish が送ったと報告した bytes の SHA-256 (publish は期待値と照らしてから送る)。
            published_input_sha256=(result.get('published_input_sha256') or '') if status == 'published' else '',
        )

    if pub_status != 0:
        sys.stderr.write(f'[pipeline] publish failed (exit {pub_status})\n')
        return pub_status
    if args.intake_sha256 and not args.dry_run and (status != 'published' or not receipt_written):
        return 1

    if status == 'published' and receipt_written:
        invoke_notification(log_path, Path(out_dir).name)

    sys.stderr.write('[pipeline] success\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
