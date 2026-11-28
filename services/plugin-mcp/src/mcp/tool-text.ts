// tool の見出しと説明の正本 (import の無い pure な module)。
//
// MCP の登録 (server.ts の createPluginServer)、管理画面と利用者の画面の api (api/plugin-spec.ts・api/my.ts)、
// 画面の見本 (web/dev-fixture.ts) が、同じ文をここから読む。画面が言うことと、利用者の Claude Code / Codex に届くものを
// 食い違わせないため。画面の bundle にも入るので、ここには import を書かない
// (server.ts が読む MCP の SDK・zod・token・script の移植を画面に持ち込まない)。
// server.ts は、既存の import を壊さないように TOOL_TEXT と ToolName を re-export する。

/** tool の見出しと説明。tools/list では、command・agent・script の tool の説明の後ろに使える name が足される。 */
export const TOOL_TEXT = {
  get_skill: {
    title: "skill の本文を読む",
    description:
      "skill の本文 (SKILL.md) と、最初に読む参照をまとめて返します。作業を始める前に、使う skill についてこれを呼びます。" +
      "長い本文は page で続きを読みます。",
  },
  get_reference: {
    title: "参照ファイルを読む",
    description:
      "skill の本文に書かれたファイル (references/… や schemas/… など) を返します。" +
      "MCP の本文に入れていないファイルなら、届け方 (prepare_runtime・get_agent・get_command・run_script) と理由を返し、" +
      "どこにも無ければ近い名前の候補を返します。" +
      "長いファイルは page で続きを読みます。",
  },
  get_command: {
    title: "slash command の本文を読む",
    description:
      "プラグインの slash command の本文を、/ の一覧の prompt と同じ形で返します。" +
      "/ の一覧に MCP の prompt が出ない client で使うときと、skill や command の本文が別の command を使うときに呼びます。",
  },
  get_agent: {
    title: "subagent の定義を読む",
    description:
      "プラグインの subagent の定義 (agents/<name>.md) と、手元の subagent として動かす手順を返します。" +
      "skill や command の本文が subagent (Task・Agent) を使うときに呼びます。",
  },
  run_script: {
    title: "検査の script を動かす",
    description: "プラグインの決定論の検査 script を、このサーバーの中で動かして結果を返します (推論はしません)。",
  },
  prepare_runtime: {
    title: "手元で動かす部品を用意する",
    description:
      "プラグインの script・hook・subagent をまとめた runtime pack を手元に用意する sh の手順と、依存・hook・subagent を" +
      "利用者の同意を得て入れる手順を返します (download は 10 分だけ使える URL)。" +
      "get_skill などの応答の先頭の「0. 手元の準備」が、未準備と出したときに呼びます。",
  },
} as const;

export type ToolName = keyof typeof TOOL_TEXT;
