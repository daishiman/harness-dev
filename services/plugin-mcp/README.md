# plugin-mcp

## 目的

repo の `plugins/` にある plugin を、管理者が付与した利用者にだけ MCP で配る Cloudflare Worker（1 つ）。
推論はしない。利用者の Claude Code や Codex が、MCP から読んだ skill の本文で推論する。

- plugin ごとに MCP の入口 `/<slug>/mcp` を持ち、OAuth（Better Auth のログインと、付与・公開・利用者の状態の 3 点確認）を通った人だけが使える。
- 管理者は画面（plugin・利用者・稼働状況・監査ログ）で、どの plugin を誰に付与するかを決める。利用者は `/my` で、自分に付与された plugin の入れ方と使い方を見る。

この README は Worker の側（起動・設定・deploy・接続）だけを書く。plugin の部品（skill・command・agent・hook・script）が
MCP のどの tool と prompt で届くか、手元のどこに入るか、取り消した後に何が残るかは、
`plugins/harness-creator/skills/ref-pkg-contract/SKILL.md` の「MCP の経路」を読む。

## 目録（build/bundles）

Worker は、`pnpm bundles`（`scripts/build-bundles.ts`）が `plugins/` から作る目録 `build/bundles/` と runtime pack
`build/public/_runtime/` を読む。どちらも生成物で `.gitignore` の対象なので、commit しない。`dev`・`build`・`typecheck`・`test`・`deploy` は
先に `pnpm bundles` を流す。目録が手元と一致するかは `plugins/harness-creator/scripts/validate-mcp-route.py --all --check-catalog` で確かめる。

## 手元で起動する

Node 22 と pnpm を使う。repo の root から:

```bash
pnpm -C services/plugin-mcp install --frozen-lockfile
pnpm -C services/plugin-mcp setup:local   # .dev.vars を作り Secret を乱数で入れる・目録を作る・D1 を --local で migrate と seed
pnpm -C services/plugin-mcp dev           # http://localhost:5173
```

- `setup:local` は、`.dev.vars` が無いときだけ `.dev.vars.example` から作る（値は画面に出さない。既にあれば変えない）。
- seed は手元の D1（`--local`）にだけ、`@example.com` の試験用アカウントを入れる。ログインの確認コードは `pnpm -C services/plugin-mcp totp` で出る。
- 試験は `pnpm -C services/plugin-mcp test`（目録を作ってから vitest）。目録を作り直さずに一部だけ回すときは
  `pnpm -C services/plugin-mcp exec vitest run <path>`。

## Secret と設定の名前

値はここにも `wrangler.jsonc` にも書かない。手元は `.dev.vars`（`.gitignore` 済み）、本番は `wrangler secret put <NAME>` で入れる。

| 名前 | 種類 | 用途 |
| --- | --- | --- |
| `BETTER_AUTH_SECRET` | secret（必須） | Better Auth の session と、TOTP の鍵の暗号化 |
| `CONTINUATION_SECRET` | secret（必須） | `run_script` の続きの token と、runtime pack の download の token の署名 |
| `GOOGLE_CLIENT_ID`・`GOOGLE_CLIENT_SECRET` | secret（任意） | Google ログイン。無ければ Google のボタンは出ない |
| `PUBLIC_ORIGIN` | var | 本番の origin（`wrangler.jsonc` の `vars`）。手元は `.dev.vars` で `http://localhost:5173` に上書きする |
| `ALLOW_PASSWORD_LOGIN` | var | email と password のログイン。本番は `false`、手元だけ `true` |

binding（`wrangler.jsonc`）は `DB`（D1）・`OAUTH_KV`（KV）・`MCP_RATE_LIMITER`（rate limit）・`ASSETS`（静的 file）。

## deploy

初めての deploy の前に、Cloudflare に資源を作り、`wrangler.jsonc` の仮の id と origin を差し替える。

1. `pnpm -C services/plugin-mcp exec wrangler d1 create plugin-mcp --location=apac` の id を `d1_databases[0].database_id` に書く。
2. `pnpm -C services/plugin-mcp exec wrangler kv namespace create OAUTH_KV` の id を `kv_namespaces[0].id` に書く。
3. `vars.PUBLIC_ORIGIN` を本番の origin にする。
4. 上の表の secret を `pnpm -C services/plugin-mcp exec wrangler secret put <NAME>` で入れる（値は対話で入れ、コマンドの引数や log に出さない）。
5. `pnpm -C services/plugin-mcp run db:migrate:remote` で表を作る。seed は本番に流さない。

そのあとは、毎回次の 1 つで deploy する。

```bash
pnpm -C services/plugin-mcp run deploy
```

`deploy` は次の順に流し、どれかが失敗したらそこで止まる。`pnpm deploy` は pnpm 自身の command なので、`run` を付けて呼ぶ。

1. 目録を 1 回だけ作る（`bundles`）。
2. 型検査（`typecheck:tsc`）と試験（`vitest run`）。
3. `vite build`。
4. 本番の D1 に、まだ当てていない migration を当てる（`db:migrate:remote`）。
5. `wrangler deploy`。

- migration を `wrangler deploy` より先に当てるのは、新しい Worker が使う表を先に作るため。
  例えば `migrations/0005_email_change_requests.sql` の表が無いと、cron の掃除（`src/cron/daily.ts`）の batch が丸ごと失敗する。
- 当ててから `wrangler deploy` が終わるまでは、前の版の Worker が新しい表の形で動く。表や列を消す・名前を変える migration は、
  前の版が困らないように、別の deploy に分けて出す。
- wrangler が適用してよいかを聞いたら、出てきた migration の名前を確かめてから答える。どんなときに聞くかは確かめていない（未確認）。
- migration だけを当てるときは `pnpm -C services/plugin-mcp run db:migrate:remote` を流す。
- `deploy` は、手元の作業ツリーをそのまま出す。`services/plugin-mcp` はまだ git に入っていないので、commit 済みかは確かめられない。
  deploy した目録の版と sha を外から確かめる手段も、まだ無い。どちらを足すかは利用者が決める。

初めての deploy のあとは、次の「本番の最初の管理者を作る」で管理者を 1 人入れる（入れるまで、誰もログインできない）。

deploy のあと、`pnpm -C services/plugin-mcp exec wrangler tail --format json` を開いたまま `run_script` を呼び、出てくる `cpuTime` で
`src/scripts/cpu-budget.ts` の `FIXED_MS`（1 呼び出しの固定費の見積もり）を確かめて直す。予算の考え方はそのファイルの頭書きに書いてある。

## 本番の最初の管理者を作る

管理者（D1 の `users.role` が `admin`）は、画面からも API からも作れない。API は利用者を `member` でしか足さず、
管理者の役割・状態・削除も変えない（`src/api/admin.ts` の頭書きの 4）。HTTP から権限を上げる経路を持たないためで、
管理者は wrangler で D1 に 1 行書いて作る。このやり方を選んだ理由は次のとおり。

- 画面や API から作る道を足すと、それ自体が権限を上げる入口になる。
- seed（`pnpm db:seed`）は `--local` だけで使う。`@example.com` の試験用アカウントと決まった password を入れるので、本番には流さない。
- 書くのは許可リスト（`users`）の 1 行だけ。Better Auth の表（`user`・`account`・`twoFactor`）は、初めてのログインで Better Auth が作る。
  `src/auth/options.ts` の `databaseHooks` は、Google が確かめた email で、許可リストに `active` で載っている人だけを通す。

前に済ませておくこと:

- 上の「deploy」の、初めての deploy の前の 1〜5 と、`run deploy` を済ませる。
- `GOOGLE_CLIENT_ID` と `GOOGLE_CLIENT_SECRET` を入れる。本番は `ALLOW_PASSWORD_LOGIN` が `false` なので、ログインは Google だけになる。
- Google の OAuth client の「承認済みのリダイレクト URI」に `<origin>/api/auth/callback/google` を入れる（`<origin>` は `PUBLIC_ORIGIN`）。

1. 管理者がまだ居ないことと、使う email が許可リストに無いことを確かめる（読むだけ）。

   ```bash
   pnpm -C services/plugin-mcp exec wrangler d1 execute plugin-mcp --remote \
     --command "SELECT id, email, role, status FROM users WHERE role = 'admin' OR email = lower('admin@example.co.jp')"
   ```

2. 許可リストに、管理者として 1 行足す。
   - `admin@example.co.jp` は、Google でログインするアカウントの email に置き換える。名前（1〜60 字）と所属（1〜80 字）も、自分の値にする。
   - 値に `'` があるときは、`''` と 2 つ重ねる。

   ```bash
   pnpm -C services/plugin-mcp exec wrangler d1 execute plugin-mcp --remote \
     --command "INSERT INTO users (id, email, name, org, status, role, created_at) VALUES (lower(hex(randomblob(16))), lower(trim('admin@example.co.jp')), '山本 花', '情報システム部', 'active', 'admin', unixepoch() * 1000) ON CONFLICT(email) DO NOTHING RETURNING id, email, role"
   ```

   - 結果に 1 行出れば、足せている。
   - 0 行なら、その email はもう載っている。既にある行は書き換えない（`ON CONFLICT(email) DO NOTHING`）ので、1 の結果を見直す。
   - email は小文字にして持つ。許可リストの判定（`src/auth/auth.ts` の `ALLOWLIST_SQL`）が、小文字で比べるため。
   - この 1 行は、監査ログ（`audit_log`）には残らない。

3. `<origin>` を開き、「Google でログインする」から 2 の email のアカウントでログインする。
   - 初めてなので、確認コード（TOTP）を登録する画面になる。認証アプリで登録し、出た 6 桁を入れる。
   - 確認コードを通った session でだけ、管理の画面と API が使える（`src/api/guard.ts` の `signedIn`・`adminOnly`）。
4. 管理の画面が出れば終わり。
   - ほかの利用者は、画面の「利用者」から足す（`member` で入る）。
   - 2 人目からの管理者も、2 と同じく wrangler で書く。もう `member` で載っている人は、2 の INSERT では変わらない（0 行）。
     その人は `--command "UPDATE users SET role = 'admin' WHERE email = lower('…') AND role = 'member' RETURNING id, email, role"` で上げる。
   - 管理者が 1 人だけだと、その人が認証アプリを失くしたとき、管理の画面に誰も入れなくなる。画面での確認コードの再設定は `member` にしか使えない。
     早めに 2 人目を足しておく。

## Claude Code と Codex からつなぐ

付与された利用者は、`/my/<slug>` の画面に出るコマンドをそのまま使う。形は次のとおり（`<origin>` は `PUBLIC_ORIGIN`）。

Claude Code:

```bash
claude mcp add --transport http <slug> <origin>/<slug>/mcp                # 実行したフォルダだけで使う
claude mcp add --transport http --scope user <slug> <origin>/<slug>/mcp   # どのフォルダでも使う
```

Claude Code で `/mcp` と打ち、`<slug>` を選んでログインする。開いたブラウザで、画面と同じアカウントと確認コードを入れて許可する。
`claude mcp list` で `<slug>` の行が Connected なら使える。

Codex（利用者が自分で `~/.codex/config.toml` に足す。このサービスは `~/.codex` を書き換えない）:

```toml
[mcp_servers.<slug>]
url = "<origin>/<slug>/mcp"
```

```bash
codex mcp login <slug>                # ブラウザを開けない端末（ssh の先など）では --no-browser を付ける
codex mcp list                        # <slug> の行が出れば登録できている
```

画面の手順の正本は `web/screens/PluginGuide.tsx`（入れ方）と `web/screens/Guide.tsx`（使い方）。
つないだ後に部品をどう呼ぶか、手元に何が入るか、接続や権限を取り消すと何が止まって何が残るかは、
`plugins/harness-creator/skills/ref-pkg-contract/SKILL.md` の「MCP の経路」を読む。
