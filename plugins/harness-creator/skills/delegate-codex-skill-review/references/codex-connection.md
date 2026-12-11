# codex 接続仕様

## 前提

- `codex` CLI がローカルにインストール済み。`scripts/check-codex-installed.py` で PATH に `codex` があるかだけを確かめる（Python 標準ライブラリの `shutil.which`。codex は起動しない）。
- 認証は CLI 側へ委ねる。保存済みの ChatGPT / API key 認証を再利用し、単発の非対話実行で API key を使う場合だけ `CODEX_API_KEY` をその invocation に限定して渡す。本 Skill は credential を保持しない。
- 公式呼出契約は同ディレクトリの `external-cli-agents-guide.md` の `codex` セクションを正本とする。

## 呼び出し形式

非対話実行の `codex exec [OPTIONS] [PROMPT]` を使う。レビュー指示を引数で、request JSON を stdin で渡し、最後の応答をファイルに書く。

```bash
codex exec --sandbox read-only \
  -o eval-log/delegate-codex-response.json \
  "$(cat plugins/harness-creator/skills/delegate-codex-skill-review/prompts/R2-codex-review.md)" \
  < eval-log/delegate-codex-request.json
```

- `[PROMPT]`（引数）: R2 プロンプト本文 (system + user を Markdown で連結)。
- stdin: `R1-delegate.md` が生成した request JSON。`io-contract.schema.json` の `input` セクションに準拠。引数の prompt があるとき、stdin は prompt の後ろに `<stdin>` ブロックとして付く。
- `-o` (`--output-last-message`): 最後の応答を response ファイルに書く。
- `--sandbox read-only`: 読み取り専用を明示する。利用者の `config.toml` の `sandbox_mode` が別の値でも、この実行は読み取り専用になる。
- 確認や sandbox を飛ばすフラグ（`--dangerously-bypass-approvals-and-sandbox` など）は付けない。シェルの alias や関数で `codex` にこのフラグが付いていると、上のとおりに打っても読み取り専用にならない。`command codex exec …` と書くと alias と関数を通らずに起動できる。

## 認証方式

- 認証は CLI に保存済みのものを使う（「前提」節）。保存が無いときは `codex login` で保存する（API key なら `printenv OPENAI_API_KEY | codex login --with-api-key`）。保存せずに単発の `codex exec` で API key を使うときだけ、`CODEX_API_KEY` をその invocation に限って渡す。本 Skill は値を読まない。
- credential を `eval-log/` に書き出さない (response JSON に混入しないこと)。

## I/O 契約

`schemas/io-contract.schema.json` を正本とする。input/output いずれも JSON。response は `-o` で書いたファイルから取得し、使う前に schema バリデーションを行う。

## 失敗時の挙動

- codex 未導入 -> R1 の preflight（`check-codex-installed.py` が exit 2）で止まり、request も response も作らない。stdout に任意拡張である旨と `status: skipped` / `reason: codex_not_installed` を案内する。
- codex がタイムアウトした、または response ファイルが書かれなかった -> 利用者が R1 の案内したコマンドを打ち直す。response が無いあいだ判定は無い（本 Skill は codex を起動せず、自動で再試行しない）。
- 応答が schema 違反 -> verdict=fail (codex 側の責務不全として記録)。
