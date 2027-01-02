// メールアドレスの変更の申請 (管理者)。利用者の画面で、利用者の一覧の上に置く。扱う範囲の正本は docs/personal-data.md の 1b。
//
// 待っている申請が 1 件も無いときは、何も出さない (見出しも置かない)。読めなかったときだけ、見出しと再試行を出す
// (黙って消すと、申請が無いのか読めなかったのかが分からない)。
// 承認と却下は、どちらも確認の modal を挟む (外側を押しても閉じない)。
//   - 承認は許可リストの鍵を変え、その人の Google の結び付きを外す (この画面では元に戻せない)。
//     承認の前に、新しいアドレスが本人のものかを本人に確かめてもらう。
//   - 却下は申請を消すだけで、本人には画面で知らせない。本人に伝えてもらう。
// 管理者本人の申請も承認できる。承認したのが自分の申請なら、onChanged の self で知らせる (session を読み直す)。

import { useState } from "react";
import { api } from "../api.ts";
import type { PendingEmailChange } from "../api.ts";
import { formatDateTime, formatInt } from "../format.ts";
import { normalizeNewEmail, personLabel } from "../logic.ts";
import { Badge, BusyButton, Facts, LoadFailed, Modal, ResponsiveList, SendFailed, useLoad, useToast } from "../ui.tsx";

type Pending = { kind: "approve" | "reject"; request: PendingEmailChange } | null;

/** 待っている申請の一覧。承認・却下の後に onChanged を呼ぶ (利用者の一覧を読み直す)。 */
export function EmailRequests({ viewerEmail, onChanged }: { viewerEmail: string; onChanged: (self: boolean) => void }) {
  const toast = useToast();
  const { load, reload } = useLoad(api.emailChanges);
  const [pending, setPending] = useState<Pending>(null);
  const [busy, setBusy] = useState(false);
  const [confirmError, setConfirmError] = useState<unknown>(null);
  const rows = load.state === "ready" ? load.data.requests : [];

  const open = (kind: "approve" | "reject", request: PendingEmailChange) => {
    setConfirmError(null);
    setPending({ kind, request });
  };

  const run = async () => {
    if (pending === null) return;
    const r = pending.request;
    const who = personLabel(r);
    setBusy(true);
    setConfirmError(null);
    try {
      if (pending.kind === "approve") {
        const done = await api.approveEmailChange(r.userId);
        toast.show({
          tone: "success",
          message: `${who} のメールアドレスを変えました`,
          sub: `次のログインから ${done.email} を使います。変わったことを本人に伝えてください。`,
        });
        onChanged(normalizeNewEmail(r.email) === normalizeNewEmail(viewerEmail));
      } else {
        await api.rejectEmailChange(r.userId);
        toast.show({
          tone: "success",
          message: `${who} の申請を却下しました`,
          sub: "メールアドレスは今のままです。本人には画面で知らせないので、却下したことを伝えてください。",
        });
      }
      setPending(null);
    } catch (e) {
      setConfirmError(e);
    } finally {
      setBusy(false);
      // 承認・却下の後も、断られた後 (もう無い・書き直された) も、今の申請を読み直す。modal は手元の値で出し続ける
      reload();
    }
  };

  const who = (r: PendingEmailChange) => (
    <>
      <span data-aidd-copy="label">{personLabel(r)}</span>
      <span className="cell-sub" data-aidd-copy="value">
        <Facts items={[r.name === null ? "名前が未登録" : (r.org ?? "所属が未登録"), r.role === "admin" ? "管理者" : null]} />
      </span>
    </>
  );

  const actions = (r: PendingEmailChange) => (
    <div className="row-actions">
      <button
        type="button"
        className="btn btn-secondary"
        disabled={busy}
        aria-label={`${personLabel(r)} のメールアドレスの変更を承認する`}
        onClick={() => open("approve", r)}
      >
        承認する
      </button>
      <button
        type="button"
        className="btn btn-tertiary"
        disabled={busy}
        aria-label={`${personLabel(r)} のメールアドレスの変更を却下する`}
        onClick={() => open("reject", r)}
      >
        却下する
      </button>
    </div>
  );

  const table = () => (
    <table className="table-nowrap" aria-label="メールアドレスの変更の申請の一覧">
      <thead>
        <tr>
          <th scope="col">名前・所属</th>
          <th scope="col">今のアドレス</th>
          <th scope="col">新しいアドレス</th>
          <th scope="col">申請した日時</th>
          <th scope="col" className="cell-actions">
            操作
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.userId}>
            <th scope="row" className="cell-wrap">
              {who(r)}
            </th>
            <td>{r.email}</td>
            <td>{r.newEmail}</td>
            <td>{formatDateTime(r.createdAt)}</td>
            <td className="cell-actions">{actions(r)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  const cards = () =>
    rows.map((r) => (
      <div className="deal-card" key={r.userId}>
        <div className="dc-main">
          <span className="dc-title" data-aidd-copy="label">
            {personLabel(r)}
          </span>
          <span className="dc-sub email-change-addr" data-aidd-copy="value">
            今のアドレス: {r.email}
          </span>
          <span className="dc-sub email-change-addr" data-aidd-copy="value">
            新しいアドレス: {r.newEmail}
          </span>
          <span className="dc-sub" data-aidd-copy="value">
            申請した日時: {formatDateTime(r.createdAt)}
          </span>
          {actions(r)}
        </div>
        <div className="dc-right">{r.role === "admin" ? <Badge tone="tag">管理者</Badge> : null}</div>
      </div>
    ));

  const list =
    load.state === "failed" ? (
      <>
        <h2 className="section-heading">メールアドレスの変更の申請</h2>
        <LoadFailed error={load.error} onRetry={reload} />
      </>
    ) : rows.length === 0 ? null : (
      <>
        <h2 className="section-heading">
          メールアドレスの変更の申請
          <span className="count" data-aidd-copy="value">
            {formatInt(rows.length)}件
          </span>
        </h2>
        <p data-aidd-copy="next_action">
          承認すると、その人のログインと利用の許可が新しいアドレスに移ります。承認の前に、新しいアドレスが本人のものかを本人に確かめてください。
        </p>
        <div className="card">
          <ResponsiveList table={table} cards={cards} />
        </div>
      </>
    );

  return (
    <>
      {list}
      {pending === null ? null : (
        <ConfirmModal
          pending={pending}
          busy={busy}
          error={confirmError}
          onCancel={() => setPending(null)}
          onConfirm={() => void run()}
        />
      )}
    </>
  );
}

// --- 確認 -----------------------------------------------------------------------------------

function ConfirmModal({
  pending,
  busy,
  error,
  onCancel,
  onConfirm,
}: {
  pending: NonNullable<Pending>;
  busy: boolean;
  error: unknown;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  const { kind, request: r } = pending;
  const approve = kind === "approve";
  return (
    <Modal
      title={approve ? "メールアドレスの変更を承認しますか" : "メールアドレスの変更を却下しますか"}
      onClose={onCancel}
      closeOnBackdrop={false}
      busy={busy}
      foot={
        <>
          <button type="button" className="btn btn-tertiary" disabled={busy} onClick={onCancel}>
            キャンセル
          </button>
          <BusyButton
            className={approve ? "btn btn-primary" : "btn btn-danger-solid"}
            busy={busy}
            busyLabel={approve ? "承認しています" : "却下しています"}
            onClick={onConfirm}
          >
            {approve ? "承認する" : "却下する"}
          </BusyButton>
        </>
      }
    >
      <dl className="def-list email-change-facts">
        <dt>利用者</dt>
        <dd>{personLabel(r)}</dd>
        <dt>所属</dt>
        <dd>{r.org ?? "未登録"}</dd>
        <dt>今のアドレス</dt>
        <dd>{r.email}</dd>
        <dt>新しいアドレス</dt>
        <dd>{r.newEmail}</dd>
        <dt>申請した日時</dt>
        <dd>{formatDateTime(r.createdAt)}</dd>
      </dl>
      {approve ? (
        <div className="caution-panel">
          <p data-aidd-copy="irreversible_warning">
            承認すると、今のアドレスではログインできなくなります。Google でログインしている人は、次から新しいアドレスの Google アカウントで入ります。この画面では元に戻せません (戻すときは、本人に今のアドレスで申請し直してもらいます)。
          </p>
          <p data-aidd-copy="next_action">新しいアドレスが本人のものかを、承認の前に本人に確かめてください。</p>
        </div>
      ) : (
        <p data-aidd-copy="next_action">
          却下すると申請が消え、メールアドレスは今のままです。本人には画面で知らせないので、却下したことを本人に伝えてください。本人は申請し直せます。
        </p>
      )}
      {error === null ? null : <SendFailed error={error} />}
    </Modal>
  );
}
