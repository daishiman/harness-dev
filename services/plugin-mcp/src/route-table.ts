// プラグインの部品の種類ごとの届け方の表 (正本)。import の無い pure な module なので、画面の bundle にも入れてよい。
// - build: scripts/build-bundles.ts の振り分け (プラグイン直下の dir と届け方) と、scripts/runtime-tar.ts の pack に入れない dir がここから引く。
// - 照合: build が build/bundles/route-rules.json に書き出し、Python の照合 (validate-mcp-route.py とその試験) が読む。
// - 画面: 部品の種類の名前 (adminLabel・userLabel) をここから引ける。
// 取り消し (revoke) の後に何が残るかの文は持たない (文は src/mcp/prep-text.ts の PREP_TEXT)。keptAfterRevoke は値だけ。
// 種類と届け方の名前は src/catalog.ts の RouteKind・RouteVia と同じ (test/scripts/route-table.test.ts が確かめる)。

export type RouteTableKind = "text" | "agent" | "command" | "hook" | "script" | "test" | "binary" | "other";
export type RouteTableVia = "body" | "run_script" | "prompt" | "agent" | "pack" | "none";

export interface RouteRow {
  kind: RouteTableKind;
  /** プラグイン直下のこの名前の dir の下は、まるごとこの種類にする (null: 直下の dir では決めない)。 */
  plugin_level_dir: string | null;
  /** どの深さでも、この名前の dir の下はこの種類にする (null: 決めない)。 */
  anyDepthDir: string | null;
  /**
   * 届け方。null はファイルごとに決める: TS 版のある script は run_script、
   * ほかは runtime pack に入れたら pack、入れなければ none。
   */
  via: RouteTableVia | null;
  /** MCP の本文 (get_skill・get_reference) に入るか。 */
  inBody: boolean;
  /** runtime pack を作るとき、pack に入るか ("some": ファイルによる。dot で始まる名前は入れず、vendor/ と manifest の dir は入れる)。 */
  inPack: boolean | "some";
  /** 管理の画面に出す名前 (どこに置いたものかを添える)。 */
  adminLabel: string;
  /** 利用者の画面に出す名前。 */
  userLabel: string;
  /** G4 の一覧 (build/bundles/g4-excluded.md) の各行の頭に出す短い名前。 */
  g4Label: string;
  /** 接続や権限を取り消した後も、手元に置いた pack の中に残るか (inPack と同じ値。文は PREP_TEXT.cleanup)。 */
  keptAfterRevoke: boolean | "some";
}

const row = (r: Omit<RouteRow, "keptAfterRevoke">): RouteRow => ({ ...r, keptAfterRevoke: r.inPack });

/** 並びは「本文」の後に、src/catalog.ts の EXCLUDED_KINDS の順 (画面と G4 の一覧に出す順)。 */
export const ROUTE_TABLE: readonly RouteRow[] = [
  row({ kind: "text", plugin_level_dir: null, anyDepthDir: null, via: "body", inBody: true, inPack: true, adminLabel: "本文と参照 (skills/・references/ などの text)", userLabel: "本文と参照", g4Label: "本文" }),
  row({ kind: "agent", plugin_level_dir: "agents", anyDepthDir: null, via: "agent", inBody: false, inPack: true, adminLabel: "サブエージェント (agents/)", userLabel: "サブエージェント", g4Label: "subagent" }),
  row({ kind: "command", plugin_level_dir: "commands", anyDepthDir: null, via: "prompt", inBody: false, inPack: true, adminLabel: "スラッシュコマンド (commands/)", userLabel: "スラッシュコマンド", g4Label: "slash command" }),
  row({ kind: "hook", plugin_level_dir: "hooks", anyDepthDir: null, via: null, inBody: false, inPack: true, adminLabel: "フック (hooks/)", userLabel: "フック", g4Label: "hook" }),
  row({ kind: "script", plugin_level_dir: null, anyDepthDir: null, via: null, inBody: false, inPack: true, adminLabel: "スクリプト (.py・.sh など)", userLabel: "スクリプト", g4Label: "script" }),
  row({ kind: "test", plugin_level_dir: null, anyDepthDir: "tests", via: "none", inBody: false, inPack: false, adminLabel: "試験のファイル (tests/)", userLabel: "試験のファイル", g4Label: "試験" }),
  row({ kind: "binary", plugin_level_dir: null, anyDepthDir: null, via: null, inBody: false, inPack: true, adminLabel: "画像などのファイル (text でないもの)", userLabel: "画像などのファイル", g4Label: "binary" }),
  row({ kind: "other", plugin_level_dir: null, anyDepthDir: null, via: null, inBody: false, inPack: "some", adminLabel: "その他のファイル (dot で始まる名前・vendor/・manifest など)", userLabel: "その他のファイル", g4Label: "その他" }),
];

/** 種類から行を引く。 */
export const ROUTE_ROW = Object.fromEntries(ROUTE_TABLE.map((r) => [r.kind, r])) as Readonly<Record<RouteTableKind, RouteRow>>;
