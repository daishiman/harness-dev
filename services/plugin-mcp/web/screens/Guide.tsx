// 使い方 (全員に共通)。プラグインを Claude Code か Codex に入れて、頼むまでの流れと、困ったときの直し方。
//
// どのプラグインでも同じことだけを書く。プラグインごとの登録のコマンドと頼み方の例は /my/<slug> (PluginGuide) にある。
// 文言は Worker の実際の応答と合わせる:
//   - 拒否の文は src/domain/check-and-audit.ts の denyMessage と同じ
//   - / の一覧の形は MCP の prompt 名 (skill の id と slash command の名前。src/mcp/server.ts の promptSkills・promptCommands)
//   - 手元で動かす部品の用意と片付けは web/components/local-runtime.tsx (正本は src/mcp/local.ts の composeRuntime)
//   - 取り消したときの効き方は src/mcp/prep-text.ts の PREP_TEXT (web/components/prep-text.tsx から出す)
// Codex の設定は利用者が自分で ~/.codex/config.toml に足す。このサービスは ~/.codex を書き換えない。

import { PREP_TEXT } from "../../src/mcp/prep-text.ts";
import { LocalRuntimeSteps } from "../components/local-runtime.tsx";
import { RevokedPermissionText } from "../components/prep-text.tsx";
import { ACCOUNT_NAV } from "../logic.ts";
import type { ScreenProps } from "../ui.tsx";

export function Guide({ navigate }: ScreenProps) {
  return (
    <section data-aidd-screen="guide">
      <h1 className="page-title">使い方</h1>
      <p data-aidd-copy="next_action">
        プラグインは、Claude Code か Codex に MCP として登録して使います。考えるのは手元の Claude Code・Codex で、このサーバーはプラグインの中身を渡し、検査を動かすだけです。手元で動かす部品 (スクリプト・フック・サブエージェント) を持つプラグインは、最初に使うときに、その部品をあなたのパソコンに用意します。
      </p>

      <div className="guide-grid">
        <section className="plugin-section" aria-labelledby="guide-install">
          <h2 className="section-heading" id="guide-install">
            入れ方 (Claude Code)
          </h2>
          <div className="card card-pad guide-card">
            <ol className="guide-steps">
              <li>
                <span className="guide-step-title" data-aidd-copy="label">
                  {/* 数と単位の間で折り返さない (狭い画面で「1」だけが行末に残る)。\u00a0 は改行しない空白 */}
                  登録のコマンドを、端末で {"1\u00a0回"}だけ実行する
                </span>
                <span className="guide-step-body" data-aidd-copy="next_action">
                  「自分のプラグイン」で、使いたいプラグインの「使い方と頼み方を見る」を開き、「Claude Code に登録するコマンド」をコピーして実行します。
                </span>
              </li>
              <li>
                <span className="guide-step-title" data-aidd-copy="label">
                  ログインする
                </span>
                <span className="guide-step-body" data-aidd-copy="next_action">
                  Claude Code で <code data-aidd-copy="value">/mcp</code> と打ち、プラグインを選んでログインします。開いたブラウザで、この管理画面と同じアカウントと確認コードを入れ、「許可する」を押します。
                </span>
              </li>
              <li>
                <span className="guide-step-title" data-aidd-copy="label">
                  つながったことを確かめる
                </span>
                <span className="guide-step-body" data-aidd-copy="next_action">
                  端末で <code data-aidd-copy="value">claude mcp list</code> を実行します。プラグインの行が{"「✔\u00a0Connected」"}なら使えます。
                </span>
              </li>
            </ol>
            <p className="guide-note" data-aidd-copy="next_action">
              既定では、コマンドを実行したフォルダでだけ使えます。どのフォルダでも使うときは、各プラグインの使い方にある「どのフォルダでも使うとき」のコマンド (
              <code data-aidd-copy="value">--scope user</code> 付き) で登録します。
            </p>
            <div className="demo-row">
              <button type="button" className="btn btn-secondary" onClick={() => navigate("/my")}>
                自分のプラグインを開く
              </button>
            </div>
          </div>
        </section>

        <section className="plugin-section" aria-labelledby="guide-ask">
          <h2 className="section-heading" id="guide-ask">
            頼み方
          </h2>
          <div className="card card-pad guide-card">
            <p data-aidd-copy="value">
              ふだんの言葉で頼めば、手元の Claude Code・Codex がプラグインの skill の一覧を読み、合う skill の本文を取りに行きます。
            </p>
            <dl className="guide-terms">
              <dt>何ができるか分からないとき</dt>
              <dd>
                <span className="guide-quote" data-aidd-copy="value">
                  「(プラグインの名前) でできることを一覧にして、いまの作業に合うものを教えて。」
                </span>
              </dd>
              <dt>使う skill を決めて頼むとき</dt>
              <dd>
                <span data-aidd-copy="value">プラグインの名前と skill の名前を文に入れると、その skill を使います。</span>
                <span className="guide-quote" data-aidd-copy="value">
                  「(プラグインの名前) の (skill の名前) で、〜して。」
                </span>
              </dd>
              <dt>伝わりやすい頼み方</dt>
              <dd>
                <span data-aidd-copy="value">何のために・何を材料に・どんな形で、の 3 つを入れます。</span>
                <span className="guide-quote" data-aidd-copy="value">
                  「来週の定例で配るので、notes/ の会議メモから、決まったことと宿題を表にまとめて。」
                </span>
              </dd>
              <dt>直してほしいとき</dt>
              <dd>
                <span data-aidd-copy="value">結果を見て、直したいところだけを伝えます。</span>
                <span className="guide-quote" data-aidd-copy="value">
                  「宿題の表に、担当と期限の列を足して。」
                </span>
              </dd>
            </dl>
            <p className="guide-note" data-aidd-copy="next_action">
              プラグインごとの例は、各プラグインの使い方にあります。写して、自分の作業に合わせて直して使えます。
            </p>
          </div>
        </section>

        <section className="plugin-section" aria-labelledby="guide-slash">
          <h2 className="section-heading" id="guide-slash">
            / の一覧から呼ぶ (Claude Code)
          </h2>
          <div className="card card-pad guide-card">
            <p data-aidd-copy="value">
              Claude Code で <kbd className="kbd" data-aidd-copy="value">/</kbd> を打つと、プラグインの skill とコマンドが「/プラグインの名前:名前 (MCP)」の形で並びます。選ぶと手順が会話に入るので、続けて頼みたいことを書きます。
            </p>
            <p className="guide-note" data-aidd-copy="value">
              <code data-aidd-copy="value">/mcp__プラグインの名前__名前</code> と打っても同じです。コマンドは、名前の後ろに空白を空けて引数を書けます (1 語なら確実に届きます。長い指示は、選んだあとに会話で続けて書きます)。呼べるものの一覧は、各プラグインの使い方にあります。
            </p>
          </div>
        </section>

        <section className="plugin-section" aria-labelledby="guide-codex">
          <h2 className="section-heading" id="guide-codex">
            入れ方 (Codex)
          </h2>
          <div className="card card-pad guide-card">
            <ol className="guide-steps">
              <li>
                <span className="guide-step-title" data-aidd-copy="label">
                  設定を、自分で config.toml に足す
                </span>
                <span className="guide-step-body" data-aidd-copy="next_action">
                  各プラグインの使い方にある「Codex の設定」(<code data-aidd-copy="value">[mcp_servers.名前]</code> と{" "}
                  <code data-aidd-copy="value">url</code> の 2 行) を、<code data-aidd-copy="value">~/.codex/config.toml</code>{" "}
                  の末尾に足して保存します。このサービスは、あなたの ~/.codex を書き換えません。
                </span>
              </li>
              <li>
                <span className="guide-step-title" data-aidd-copy="label">
                  ログインする
                </span>
                <span className="guide-step-body" data-aidd-copy="next_action">
                  端末で <code data-aidd-copy="value">codex mcp login 名前</code>{" "}
                  を実行し、開いたブラウザでログインします。ブラウザを開けない端末では、末尾に{" "}
                  <code data-aidd-copy="value">--no-browser</code> を付けると URL が出ます。
                </span>
              </li>
              <li>
                <span className="guide-step-title" data-aidd-copy="label">
                  つながったことを確かめて、頼む
                </span>
                <span className="guide-step-body" data-aidd-copy="next_action">
                  <code data-aidd-copy="value">codex mcp list</code> にプラグインの行が出れば登録できています。Codex を開き、Claude Code
                  と同じように、ふだんの言葉で頼みます。
                </span>
              </li>
            </ol>
          </div>
        </section>
      </div>

      <section className="plugin-section" aria-labelledby="guide-local">
        <h2 className="section-heading" id="guide-local">
          手元で動かす部品
        </h2>
        <div className="card card-pad guide-card">
          <p data-aidd-copy="value">
            サブエージェントは、入れなくても、手順の途中で要るときに手元の Claude Code・Codex が定義を読んで動かします。入れると、Claude Code でも Codex でも名前で呼べます (書き先と呼び方は下の手順)。
          </p>
          <p data-aidd-copy="value">スクリプト・フック・サブエージェントを持つプラグインは、次のように、あなたのパソコンに部品を用意します。</p>
          <LocalRuntimeSteps />
        </div>
      </section>

      <section className="plugin-section" aria-labelledby="guide-trouble">
        <h2 className="section-heading" id="guide-trouble">
          困ったとき
        </h2>
        <div className="card card-pad guide-card">
          <dl className="guide-terms guide-trouble">
            <dt>「! Needs authentication」と出る</dt>
            <dd>ログインがまだか、期限が切れています。Claude Code で /mcp と打ち、プラグインを選んでログインし直します。</dd>
            <dt>「✘ Failed to connect」と出る</dt>
            <dd>
              サーバーに届いていません。ネットワークにつながっているか、登録したコマンドの接続先が使い方の画面と同じかを確かめます。直らなければ管理者に知らせてください。
            </dd>
            <dt>「このプラグインを使う権限がありません」と返る</dt>
            <dd>権限が取り消されたか、プラグインが止められています。使い続けたいときは、管理者に頼んでください。</dd>
            <dt>「用意できませんでした」と出る</dt>
            <dd>部品を取りに行く URL の期限が切れたか、権限が取り消されています。手元の Claude Code・Codex に「もう一度用意して」と頼みます。続くときは管理者に知らせてください。</dd>
            <dt>「呼び出しが多すぎます」と返る</dt>
            <dd>短い間に呼び出しが続きました。1 分ほど待ってから、もう一度頼みます。</dd>
            <dt>別のアカウントでつなぎ直したい</dt>
            <dd>/mcp でプラグインを選び、「Clear authentication」でログインを消してから、ログインし直します。</dd>
            <dt>確認コードのアプリを入れた端末を替えた</dt>
            <dd>
              前の端末がまだ手元にあれば、右上のメニューの「{ACCOUNT_NAV.label}」で登録し直せます。前の端末が無くてログインできないときは、管理者に「確認コードの再設定」を頼みます。
            </dd>
            <dt>使わなくなったアプリの接続を切りたい</dt>
            <dd>
              「{ACCOUNT_NAV.label}」の「MCP の接続」の「切る」で、接続を取り消せます。{PREP_TEXT.revokeConnection}
              取り消しても権限は残るので、また使うときは、もう一度ログインすればつながります。
            </dd>
          </dl>
        </div>
      </section>

      <p data-aidd-copy="irreversible_warning">
        <RevokedPermissionText />
        手元に残る部品と片付け方は、上の「手元で動かす部品」の最後の手順にあります。
      </p>
    </section>
  );
}
