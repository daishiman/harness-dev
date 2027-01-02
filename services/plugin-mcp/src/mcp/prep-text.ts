// 手元の準備の文の正本 (import の無い pure な module)。
//
// MCP の応答 (local.ts の prepLead・prepStep・composeRuntime) と、利用者・管理者の画面の手順
// (web/components/local-runtime.tsx) が、同じ文をここから読む。画面の bundle にも入るので、ここには import を書かない
// (Worker の部品 (MCP の SDK・token・script の移植) を画面に持ち込まない)。
// 文言を変えるときはここだけを直す。手元で動く runtime/runtime.py は TS を読めないので、同じ文を定数に写して持つ。
// 写しと違いの理由は test/runtime/runtime-py-text.test.ts の表にあり、そこで値を照らす。
// local.ts は、既存の import を壊さないように PREP_TEXT を re-export する。

// 取消の効き方 (src/runtime/route.ts で確かめた事実)。
// - 接続の取消は KV の grant を消す。MCP の呼び出しは止まるが、runtime token は接続の id を持たず、route.ts は KV を
//   読まないので、出した token は期限まで pack を取りに行ける。
// - 権限の取消 (D1 の grants の行を消す) は、MCP の呼び出しも download も止める (route.ts の 3 点確認が 403)。
// 「10 分」は src/runtime/token.ts の RUNTIME_TOKEN_TTL_MS。ここは import を書けないので、test/mcp/prep-text.test.ts が
// 値と文を照らす。
const REVOKE_CONNECTION =
  "接続を取り消すと、MCP の呼び出しは止まります。" +
  "ただし、取り消す前に受け取った download の URL は、期限 (受け取ってから 10 分) が切れるまで pack を取りに行けます。";
const REVOKE_PERMISSION = "管理者が権限を外すと、MCP の呼び出しも pack の download も止まります (download の URL の期限の内でも止まります)。";
// runtime/runtime.py の CODEX_TRUST_NOTE と同じ文 (hooks print・status・install も出す)。
const CODEX_TRUST =
  "Codex は、入れた hook を /hooks で中身を確かめて信頼 (trust) するまで動かしません。" +
  "project の .codex/ を読むには、その project を trusted にしておく必要もあります。";

/**
 * 手元の準備の文。get_skill・get_agent・command の「0. 手元の準備」、prepare_runtime の応答、instructions の先頭、
 * 画面の「手元で動かすもの」の手順が使う。
 * 文の中の `…` は命令の名前 (画面は code として出す)。
 */
export const PREP_TEXT = {
  consent:
    "入っていない項目 (依存・hook・subagent) は、print で中身を利用者に見せ、同意を得てから入れます。" +
    "利用者が断った項目は、この会話では尋ね直しません。",
  envReset: "Bash の呼び出しをまたぐと変数は消えるので、script を呼ぶたびに DIR を決め直し、export してから本文どおりに呼びます。",
  /** 接続の取消と権限の取消の効き方を並べた文 (revokeConnection と revokePermission をつないだもの)。 */
  revoke: REVOKE_CONNECTION + REVOKE_PERMISSION,
  revokeConnection: REVOKE_CONNECTION,
  revokePermission: REVOKE_PERMISSION,
  /** 取り消した後も手元に残るものと、片付け方。<slug> は pack の置き場の、プラグインごとの dir。 */
  cleanup:
    "接続を取り消しても、権限を外されても、手元に置いた pack と、入れた hook・agent は残ります。" +
    "片付けるには、hook・agent を入れた project ごとに、Claude Code の分も Codex の分も `runtime.py hooks uninstall`・`agents uninstall` で外します。" +
    "その後で、pack の置き場を <slug> の dir ごと消します (前の版の分も消えます)。",
  setupWhere: "pack の script が使う依存を、pack の dir の中に入れます (利用者の project には書きません)。",
  setupSkipped:
    "--ignore-scripts なので、依存の install script (例: playwright の browser を取りに行く postinstall) は動きません。" +
    "要る段があれば、利用者に確かめてから手で動かします。",
  noOverwrite: "同じ名前の file が利用者のものとしてあれば、上書きせずに止まります。",
  // runtime/runtime.py の「書き先の守り」(write_scope_problem・SCOPE_NEXT_STEP) と同じことを言う
  writeScope:
    "home の dir で動かしたときや、書き先が project の外 (symlink の先を含む)・利用者全体の設定 (~/.claude・~/.codex) の中になるときは、" +
    "install と uninstall は何も書かずに止まります。project の dir で動かすか、`--project <dir>` を渡します。",
  claudeHooks:
    "Claude Code: 書き先は <project>/.claude/settings.local.json (その人だけの設定。git に入れません)。入れた後は Claude Code を開き直すか /hooks で確かめると効き始めます。",
  codexHooks: `Codex: 書き先は <git の根>/.codex/hooks.json。${CODEX_TRUST}`,
  claudeAgents:
    "Claude Code: <project>/.claude/agents/<name>.md に書きます。Agent (Task) tool の subagent_type にその name を指定して呼びます (開き直すか /agents で確かめます)。",
  codexAgents:
    "Codex: <git の根>/.codex/agents/<name>.toml に書きます (name の - は _ にします)。その name の custom agent として呼びます (project を trusted にしておきます)。",
} as const;

/** pack を取りに行って確かめるのに、どのプラグインでも要るコマンド。この後に、プラグインごとの needs (python3 など) が続く。 */
export const RUNTIME_BASE_NEEDS = ["curl", "tar", "sha256sum か shasum"] as const;
