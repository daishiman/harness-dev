// src/mcp/prep-text.ts の PREP_TEXT (MCP の応答と同じ文) を、画面に出す部品。
//
// 取り消したときの効き方と、手元に残る部品の片付け方は、画面ごとに文を書かず、ここの部品から出す。
// 画面にだけある文 (会話に読み込んだ内容は消せない・片付けの頼み方) も、ここに 1 度だけ書く。

import { Fragment } from "react";
import { PREP_TEXT } from "../../src/mcp/prep-text.ts";

/** PREP_TEXT の文をそのまま出す。`…` で囲んだところは命令の名前なので code にする (言い換えない)。 */
export function PrepText({ text }: { text: string }) {
  return (
    <>
      {text.split("`").map((s, i) => (
        <Fragment key={i}>{i % 2 === 1 ? <code data-aidd-copy="value">{s}</code> : s}</Fragment>
      ))}
    </>
  );
}

/** 権限を外したときの効き方。外す側 (管理者) と外される側 (利用者) に同じ文を出す。 */
export function RevokedPermissionText() {
  return <>{PREP_TEXT.revokePermission}それまでに会話へ読み込んだ内容は、こちらからは消せません。</>;
}

/** 取り消した後も手元に残る部品と、その片付け方。slug が null なら、どのプラグインにも言える形にする。 */
export function CleanupText({ slug }: { slug: string | null }) {
  return (
    <>
      <PrepText text={PREP_TEXT.cleanup} />
      手元の Claude Code・Codex に「{slug ?? "(プラグインの名前)"} の手元の部品を片付けて」と頼むと、この手順で片付けます。
    </>
  );
}
