// MCP の接続 (OAuth の grant) の一覧と、切る操作。アカウントの画面 (本人) と利用者の画面 (管理者が member の分) が使う。
//
// 「切る」は接続の取消。消えるのは接続 (KV にある MCP の鍵の記録) だけで、プラグインの権限 (D1) は残る。アプリからつなぎ直せる。
// 鍵を作り直すだけで取り返せるので、確認の modal は挟まずに、すぐ切って toast で知らせる。
// 取り消したときの効き方は、src/mcp/prep-text.ts の PREP_TEXT.revokeConnection の文で出す (画面に写さない)。
// 出すのはプラグイン・アプリの名前・日時だけ。IP アドレスや端末の情報は持たない (docs/personal-data.md 2a)。

import { useState } from "react";
import { PREP_TEXT } from "../../src/mcp/prep-text.ts";
import type { Connection, ConnectionList } from "../api.ts";
import { formatDate } from "../format.ts";
import { BusyButton, EmptyState, Facts, ResponsiveList, useToast } from "../ui.tsx";

/** 誰の接続を見ているか。説明と toast の文が変わる (本人は「自分で」、管理者は「本人が」つなぎ直す)。 */
export type ConnectionAudience = "self" | "admin";

const TEXT = {
  self: {
    note: `「切る」で、そのアプリの接続 (MCP の鍵) を取り消します。${PREP_TEXT.revokeConnection}使えるプラグインはそのまま残るので、アプリからもう一度つなぐと使えます (ブラウザーでのログインを求められます)。手放した端末や、使わなくなったアプリの接続を切るときに使います。`,
    done: "使えるプラグインは残っています。使うときは、アプリからつなぎ直してください。",
    empty: "アプリから MCP につなぐと、ここに出ます。",
  },
  admin: {
    note: `「切る」で、その接続 (MCP の鍵) を取り消します。${PREP_TEXT.revokeConnection}この人のプラグインの権限は残るので、本人がアプリからつなぎ直すと、また使えます。使えないようにするには、使えるプラグインから外すか、停止してください。`,
    done: "この人の権限は残っています。本人がアプリからつなぎ直すと、また使えます。",
    empty: "この人は、まだアプリから MCP につないでいません。",
  },
} as const;

const TRUNCATED = "多すぎるため、一部だけを出しています。使わないものを切ってから読み込み直すと、残りが出ます。";

const pluginOf = (c: Connection) => c.plugin ?? "プラグイン不明";
const clientOf = (c: Connection) => c.client ?? "名乗っていないアプリ";
const expiresOf = (c: Connection) => (c.expiresAt === null ? "期限なし" : formatDate(c.expiresAt));

/** 切ると何が消え、何が残るかの説明。一覧の前に置く。 */
export function ConnectionsNote({ audience }: { audience: ConnectionAudience }) {
  return <p data-aidd-copy="next_action">{TEXT[audience].note}</p>;
}

/**
 * 接続の一覧。revoke は API を呼ぶだけの関数で、終わったら (失敗しても) onChanged で読み直す
 * (画面で一覧を作り直さない。別の端末で切られていたときも、読み直した結果に合わせる)。
 */
export function ConnectionsList({
  audience,
  list,
  revoke,
  onChanged,
}: {
  audience: ConnectionAudience;
  list: ConnectionList;
  revoke: (id: string) => Promise<unknown>;
  onChanged: () => void;
}) {
  const toast = useToast();
  const [busyId, setBusyId] = useState<string | null>(null);

  const cut = async (c: Connection) => {
    setBusyId(c.id);
    try {
      await revoke(c.id);
      toast.show({ tone: "success", message: `${pluginOf(c)} の接続を切りました`, sub: TEXT[audience].done });
    } catch (e) {
      toast.fail(e);
    } finally {
      setBusyId(null);
      onChanged();
    }
  };

  if (list.connections.length === 0) {
    return (
      <EmptyState title="MCP の接続はありません">
        <p data-aidd-copy="next_action">{TEXT[audience].empty}</p>
      </EmptyState>
    );
  }

  const button = (c: Connection) => (
    <BusyButton
      className="btn btn-secondary"
      busy={busyId === c.id}
      busyLabel="切っています"
      disabled={busyId !== null}
      aria-label={`${pluginOf(c)} (${clientOf(c)}) の接続を切る`}
      onClick={() => void cut(c)}
    >
      切る
    </BusyButton>
  );

  const table = () => (
    <table className="table-nowrap" aria-label="MCP の接続の一覧">
      <thead>
        <tr>
          <th scope="col">プラグイン</th>
          <th scope="col">アプリ</th>
          <th scope="col">つないだ日</th>
          <th scope="col">使わずにいると切れる日</th>
          <th scope="col">操作</th>
        </tr>
      </thead>
      <tbody>
        {list.connections.map((c) => (
          <tr key={c.id}>
            <th scope="row" className="cell-wrap">
              {pluginOf(c)}
            </th>
            <td>{clientOf(c)}</td>
            <td>{formatDate(c.createdAt)}</td>
            <td>{expiresOf(c)}</td>
            <td className="cell-actions">{button(c)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  const cards = () =>
    list.connections.map((c) => (
      <div className="deal-card" key={c.id}>
        <div className="dc-main">
          <span className="dc-title" data-aidd-copy="label">
            {pluginOf(c)}
          </span>
          <span className="dc-sub" data-aidd-copy="value">
            <Facts items={[clientOf(c), `${formatDate(c.createdAt)}につないだ`, `切れる日: ${expiresOf(c)}`]} />
          </span>
          <div className="demo-row">{button(c)}</div>
        </div>
      </div>
    ));

  return (
    <>
      <div className="card">
        <ResponsiveList table={table} cards={cards} />
      </div>
      {list.truncated ? (
        <div className="caution-panel">
          <p data-aidd-copy="next_action">{TRUNCATED}</p>
        </div>
      ) : null}
    </>
  );
}
