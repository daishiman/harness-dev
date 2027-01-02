// 大きな fixture を文字列で読む (JSON の型推論を tsc にさせない)。
// wildcard の ambient module は import/export の無い script の .d.ts に置く (module の中では効かない)。
declare module "*?raw" {
  const text: string;
  export default text;
}

// 画面の source をまとめて文字列で読む (test/web/send-failed.test.ts)。Vite の import.meta.glob のうち、使う形だけを書く
// (vite/client の型を丸ごと入れると、Worker の型 (@cloudflare/workers-types) と混ざる)。
interface ImportMeta {
  glob<T>(pattern: string, options: { query: "?raw"; import: "default"; eager: true }): Record<string, T>;
}
