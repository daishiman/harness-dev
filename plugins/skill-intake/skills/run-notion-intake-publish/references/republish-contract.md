# Republish Contract — run-notion-intake-publish

## 入力前提 (precondition)

呼び出し元 (人間 or 上位 skill) は次を満たした状態で本 skill を起動する。上の 5 行は SKILL.md の「1. 引数正規化とローカル検査」、次の 2 行は「2. 接続検査」、下の 2 行は pipeline の最初の段 verify_assets が検査する。

| 前提 | 検査方法 | 不成立時 |
|---|---|---|
| `output/<hint>/intake.json` 存在 | `test -f` | exit 2 |
| intake.json が公開写し (`publication` か `legacy_publication` を持つ) でないとき、`output/<hint>/context.json` 存在 (Phase 9 が組み立てた render と fidelity の入力。公開写しなら intake.json 自体が入力なので要らない) | 公開写しの判定 (SKILL.md の 1 と同じ式) の後に `test -f` | exit 2 (Phase 9 へ戻る) |
| `output/<hint>/notion-manifest.json` 存在 | `test -f` | exit 2 |
| `output/` にトークンに見える文字列が無い | `bash "$PLUGIN_ROOT/hooks/pre-publish-secret-scrub.sh" </dev/null` | exit 2 |
| 未解決の復元記録が無い (`notion-rollback*.json` のうち名前が `.resolved.json`・`.superseded.json` で終わらないものに、`in_progress`・`needs_recovery`・読めない記録が無い。`/intake-revise` の `notion-rollback-<rev>.json` も含む) | SKILL.md の 1 の python | exit 1 (SKILL.md の「復元記録の扱い」) |
| Notion の準備 (`mmdc`・config・db_id・Keychain のトークン・DB の GET) | `validate-notion-ready.py --check-api` | `mmdc` 不在は exit 3、設定ファイル・db_id・利用テナントの資格情報参照設定の不備は exit 2、Keychain のトークン取得失敗・HTTP 401 は exit 44 (Keychain セットアップ案内)、その他の GET 失敗は exit 1 |
| Notion DB スキーマ整合 | `verify_notion_schema.py --on-conflict skip-warn` | 差分があっても exit 0 (差分は `eval-log/notion-conflicts.json`)。設定ファイル・db_id・利用テナントの資格情報参照設定の不備は exit 2、Keychain のトークン取得失敗・HTTP 401 は exit 44、その他の GET 失敗は exit 1 |
| `notion-manifest.json` が読める | pipeline の verify_assets (`verify_notion_assets.py`) | exit 2 (manifest の不正・不在) |
| アセット (PNG/SVG) 全数揃い | pipeline の verify_assets (All-or-Nothing) | exit 1 (欠落・ハッシュ不一致) |

## exit code 規約

本 skill は pipeline と各検査の exit code をそのまま呼び出し元へ返す。どの段で止まったかは `output/<hint>/notion-log.json` の `stage` (pipeline の段) か、検査 script の stderr で確かめる。

| code | 意味 | 主な発生元 (`stage`) | 呼び出し元の期待挙動 |
|---|---|---|---|
| 0 | publish 成功 | `publish` | `notion-url.txt` を読み次工程へ |
| 1 | 検査 FAIL・停止 | 未解決の復元記録 (SKILL.md の 1)、`verify_assets` (アセット欠落・破損)、`render` (入力の検証エラー)、`quality_gate` (FAIL)、`publish` (Notion API の失敗 (401 以外)・未解決の復元記録)、接続検査の GET 失敗、`--on-conflict fail-stop` の blocking な差分 | 即停止。自動で再試行しない。`stage` と stderr を読み原因を直してから再実行 (未解決の復元記録は SKILL.md の「復元記録の扱い」) |
| 2 | 入力・設定の不備、公開前ガードの停止 | precondition、secret-scrub、config・db_id・利用テナントの資格情報参照設定、`manifest_missing`、`verify_assets` (manifest 不正)、`result_repair`、`render` (入力の読み込み失敗)、`fidelity_guard` (pass 以外。warn も)、`quality_gate` (blocks の不備・読み込み失敗)、`publish` (入力・設定の不備) | 即停止。retry せず原因解析。`fidelity_guard` なら `fidelity-report.md` を読む |
| 3 | 環境不備 | `validate-notion-ready.py` (`mmdc` 不在) | Mermaid CLI (`mmdc`) を入れてから再実行 |
| 44 | Keychain のトークン取得失敗・HTTP 401 | `validate-notion-ready.py`、`verify_notion_schema.py`、`publish` | Keychain の登録を案内 (`../../../references/keychain-setup.md`)。`publish` で出たときは `notion-rollback.json` の `status` も確かめる |
| 51 | target 解決不能・食い違い | `target_resolution`、`target_mismatch`、`publish` (`--require-update` で page_id 無し・create 不許可) | 即停止。再公開なら `--page-id`/`--page-url` を付すか orphan を解消、初回なら `intake.json` の `notion_target` を確かめてから再実行 (`mode=update` は SKILL.md の 1 が `--revise` に直すので、create へ書き換えない。形が崩れていれば Phase 9 からやり直す) |
| 52 | 対象 page が別 DB に属する | `publish` | 即停止。`--database-id` か対象 page を見直す |

> exit 51 は初回 / 再公開の両経路で発火する。再公開 (`--revise` = update 専用) では
> update 先 `page_id` を `--page-id` / `--page-url` / 既存 `notion-publish-result.json` の
> いずれからも解決できないと stage=`target_resolution`、既存 result の `page_id` が要求値と
> 食い違う (orphan 化) と stage=`target_mismatch` で、どちらも verify_assets より前に止まる。
> quality_gate の page_id_consistency は同じ照合を publish の直前にもう一度行う。
> 初回経路で `intake.json` の `notion_target` が `mode=update` なら、SKILL.md の 1 がその
> `page_id` で `--revise` に直す (指定 page への create fallback を禁止するため)。それ以外で
> `mode=create-explicit` かつ `allow_create=true` でないなら stage=`target_resolution`
> の exit 51 で fail-closed する。いずれも新規ページ量産・別ページ上書きを publish 前に
> 構造的に封鎖するための契約。

## 不変条件 (invariants)

1. 本 skill 内で `intake.json`・`context.json` (あれば)・`notion-manifest.json` を書き換えない。読み取り専用。
2. pipeline 内の順序は `verify_assets → render → fidelity_guard → quality_gate → publish` で固定。
   fidelity_guard は verdict が pass 以外 (warn も) なら exit 2 で止める。
3. トークンを環境変数や CLI 引数に載せない。Keychain helper 経由のみ。
4. 失敗時も `notion-log.json` は書き出す (silent-fail 禁止)。`notion-url.txt` は
   成功 URL 確定時のみ書く (失敗時の空ファイル残置は初回翻訳ゲートを恒久 False 化し
   retry デッドエンドになるため。再実行での自動回復性を優先)。
5. 公開の記録は、送った intake の bytes に結び付ける。pipeline は公開の前に `--intake` の
   SHA-256 を取って publish に `--expect-intake-sha256` で渡し、publish は読んだ bytes が
   違えば Notion に触れずに exit 2 で止まる。公開できたら `notion-publish-result.json` と
   `notion-log.json` に `published_input_sha256` (送った bytes。後から変えない) を、log に
   `intake_sha256` (この公開が表す `intake.json`。公開の時点では同じ値) を書く。
   `intake_sha256` を結び直すのは `run-intake-revise` の昇格だけで、作り直した `intake.json`
   を指すようにする。後続 (`run-intake-next-action` の `decide-mode.py` と harness-creator の
   `validate-intake-publish-ready.py`) は、3 つの値がそろい、result と log の
   `published_input_sha256` が等しく、`intake_sha256` が今の `intake.json` と一致するときだけ
   公開済みとして扱う。digest を持たない以前の記録も止める (公開した内容と今の `intake.json`
   が同じだと確かめる手段が無く、通せば公開後の書き換えを見逃す)。戻り方は
   `/intake-publish <hint>` で同じページへ公開し直すことで、page は update なので増えない。

## 再公開拒否ルール

Notion API は冪等な page update を提供する一方、誤った状態での再公開は外部リンク
破壊・差分逆流を引き起こす。本 skill は次の条件に該当した場合、publish に進まず
即停止する (再公開は update 専用: `page_id` 不変前提)。

- `fidelity-guard verdict != pass` → exit 2 (構造粒度ガードが未通過のまま view を
  上書きすると canonical との差分が逆流するため hard-fail。pipeline が render の後に
  検査し、判定は `output/<hint>/fidelity-report.json` の `verdict` に残る。
  `fidelity-report.md` を読み、初回は Phase 9 の context.json の組み立て (phase 成果物の経路は render) から
  やり直して再実行する。公開済みのページは `/intake-revise` で直す)

### 参考: 未実装の拒否条件 (機械判定しない)

次の 2 条件は設計上の案で、pipeline にも各 script にも実装が無い。SKILL.md の
Checklist の対象ではなく、exit code も発火しない。

- `intake.json.updated_at < notion-manifest.json.updated_at` (manifest が intake より
  新しい状態は手動編集または前回 publish 中断の痕跡)。どちらのファイルにも
  `updated_at` を書く producer が無いので、今は比べられない。
- `now - notion-publish-result.json.published_at < 60s` (前回 publish から 60 秒未満の
  連続起動は rate-limit / 二重発火事故の典型)。`published_at` は書かれるが、
  比べる実装が無い。

## 不変条件の補足: 冪等性と page_id

1. 初回 (成功痕跡なし) は `intake.json` の `notion_target`
   (`mode=create-explicit` かつ `allow_create=true`) を pipeline が `--allow-create` へ
   翻訳したときだけ create を許可する。再公開は `--revise` の update 専用で、
   `page_id` 源は `--page-id` / `--page-url` / `notion-url.txt` / 既存 `notion-publish-result.json` の
   優先順に解決する (いずれも無ければ exit 51)。
2. `page_id` は canonical key であり、再公開で変えてはならない。食い違いは
   stage=`target_mismatch` の exit 51 で止まる。
3. 同一 intake/manifest での再起動は **冪等** であること (Notion 側 page の内容が
   等価収束する)。pipeline 内 render 出力がバイト一致しない場合でも、ブロック構造の
   論理等価性が保たれていれば合格とする。
