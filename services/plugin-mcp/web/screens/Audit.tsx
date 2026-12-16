// 監査ログ (T08)。誰が・いつ・どのプラグインを・許可されたか拒否されたかを読む。
//
// 記録は 90 日で毎日の Cron が消す。ここから手で消せるのは 1 回 500 件まで (MAX_AUDIT_DELETE)。
// 「監査ログを消した」という記録そのものは消せない (auditSelectable)。消すのは元に戻せないので確認を挟む。

import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import { api, MAX_AUDIT_DELETE } from "../api.ts";
import type { AuditFilter, AuditRow, GrantsView } from "../api.ts";
import { eventLabel, formatDateTime, formatInt, methodLabel, reasonLabel } from "../format.ts";
import { useBulkSelection } from "../hooks/ux-patterns.tsx";
import { auditSelectable, auditWho, overLimit, sortUsers } from "../logic.ts";
import { Badge, BusyButton, EmptyState, Facts, LoadFailed, Loading, Modal, ResponsiveList, SendFailed, useLoad, useToast } from "../ui.tsx";
import type { ScreenProps } from "../ui.tsx";

const PAGE = 100;

type Rows = { state: "loading" } | { state: "failed"; error: unknown } | { state: "ready"; rows: AuditRow[]; nextBefore: number | null };

export function Audit(_: ScreenProps) {
  const id = useId();
  const people = useLoad(api.grants);
  const [filter, setFilter] = useState<Omit<AuditFilter, "before" | "limit">>({});
  const [rows, setRows] = useState<Rows>({ state: "loading" });
  const [more, setMore] = useState(false);

  const fetchFirst = useCallback(async () => {
    setRows((r) => (r.state === "ready" ? r : { state: "loading" }));
    try {
      const page = await api.audit({ ...filter, limit: PAGE });
      setRows({ state: "ready", rows: page.rows, nextBefore: page.nextBefore });
    } catch (error) {
      setRows({ state: "failed", error });
    }
  }, [filter]);

  useEffect(() => {
    void fetchFirst();
  }, [fetchFirst]);

  const loadMore = async () => {
    if (rows.state !== "ready" || rows.nextBefore === null) return;
    setMore(true);
    try {
      const page = await api.audit({ ...filter, limit: PAGE, before: rows.nextBefore });
      setRows({ state: "ready", rows: [...rows.rows, ...page.rows], nextBefore: page.nextBefore });
    } catch (error) {
      setRows({ state: "failed", error });
    } finally {
      setMore(false);
    }
  };

  return (
    <section data-aidd-screen="audit">
      <h1 className="page-title">監査ログ</h1>
      <p data-aidd-copy="next_action">新しい順に並びます。記録は 90 日で自動で消えます。絞り込むと、その条件に合うものだけを読みます。</p>
      <Filters id={id} view={people.load.state === "ready" ? people.load.data : null} filter={filter} onChange={setFilter} />
      {rows.state === "loading" ? <Loading /> : null}
      {rows.state === "failed" ? <LoadFailed error={rows.error} onRetry={() => void fetchFirst()} /> : null}
      {rows.state === "ready" ? (
        <AuditList rows={rows.rows} hasMore={rows.nextBefore !== null} more={more} onMore={() => void loadMore()} reload={() => void fetchFirst()} />
      ) : null}
    </section>
  );
}

function Filters({
  id,
  view,
  filter,
  onChange,
}: {
  id: string;
  view: GrantsView | null;
  filter: Omit<AuditFilter, "before" | "limit">;
  onChange: (f: Omit<AuditFilter, "before" | "limit">) => void;
}) {
  return (
    <div className="card card-pad audit-filters" role="search" aria-labelledby={`${id}-filters`}>
      <h2 className="section-heading" id={`${id}-filters`}>
        絞り込み
      </h2>
      <div className="audit-filter-row">
        <div className="field">
          <label htmlFor={`${id}-user`}>利用者</label>
          <select id={`${id}-user`} value={filter.user ?? ""} onChange={(e) => onChange({ ...filter, user: e.target.value || undefined })}>
            <option value="">すべての利用者</option>
            {sortUsers(view?.users ?? []).map((u) => (
              <option key={u.id} value={u.id}>
                {u.name === null ? u.email : `${u.name} (${u.email})`}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor={`${id}-plugin`}>プラグイン</label>
          <select id={`${id}-plugin`} value={filter.plugin ?? ""} onChange={(e) => onChange({ ...filter, plugin: e.target.value || undefined })}>
            <option value="">すべてのプラグイン</option>
            {view?.plugins.map((p) => (
              <option key={p.slug} value={p.slug}>
                {p.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor={`${id}-day`}>日付 (UTC)</label>
          <input id={`${id}-day`} type="date" value={filter.day ?? ""} onChange={(e) => onChange({ ...filter, day: e.target.value || undefined })} />
        </div>
      </div>
    </div>
  );
}

function AuditList({
  rows,
  hasMore,
  more,
  onMore,
  reload,
}: {
  rows: AuditRow[];
  hasMore: boolean;
  more: boolean;
  onMore: () => void;
  reload: () => void;
}) {
  const toast = useToast();
  const getId = useCallback((r: AuditRow) => String(r.id), []);
  const sel = useBulkSelection(rows, getId, auditSelectable);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const tooMany = overLimit(sel.count, MAX_AUDIT_DELETE);
  const selectedIds = useMemo(() => [...sel.selected].map(Number), [sel.selected]);
  const selecting = sel.count > 0;
  const headRef = useRef<HTMLHeadingElement | null>(null);
  // 消し終えたあとなどで操作の帯が消えると、focus を持っていたボタンも消える。行き場を失った focus を見出しへ戻す
  const wasSelecting = useRef(false);
  useEffect(() => {
    if (wasSelecting.current && !selecting) {
      const a = document.activeElement;
      if (a === null || a === document.body || !a.isConnected) headRef.current?.focus();
    }
    wasSelecting.current = selecting;
  }, [selecting]);

  const runDelete = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await api.deleteAudit(selectedIds);
      toast.show({ tone: "success", message: `監査ログを ${formatInt(r.deleted)}件 消しました`, sub: "消したという記録は残ります。" });
      sel.clearSelection();
      setConfirm(false);
      reload();
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  if (rows.length === 0) {
    return (
      <EmptyState title="条件に合う記録はありません">
        <p data-aidd-copy="next_action">絞り込みの条件を外すか、別の日付を選んでください。</p>
      </EmptyState>
    );
  }

  // 結果は印 (許可 / 拒否) と、その下の理由に分ける。理由は拒否のときだけでなく、
  // 監査ログの削除 (許可・'deleted:N') の件数のように、許可の記録にも付くことがある。
  const result = (r: AuditRow) => (
    <>
      {r.allowed ? <Badge tone="success">✓ 許可</Badge> : <Badge tone="danger">× 拒否</Badge>}
      {r.reason === null ? null : (
        <span className="cell-sub" data-aidd-copy="value">
          {reasonLabel(r.reason)}
        </span>
      )}
    </>
  );

  // 種類 (大きな分け方) を先に、操作の中身を下に置く。中身が無い記録は種類だけ。
  const what = (r: AuditRow) => {
    const method = methodLabel(r.event, r.method);
    return (
      <>
        {eventLabel(r.event)}
        {method === "—" ? null : (
          <span className="cell-sub" data-aidd-copy="value">
            {method}
          </span>
        )}
      </>
    );
  };

  // checkbox は 18px なので、label (44px の押せる面) で包む。消せない記録は、その旨の文字を出す。
  const pick = (r: AuditRow, i: number, text: string | null) =>
    auditSelectable(r) ? (
      <label className="check-hit">
        <input
          type="checkbox"
          aria-label={`${formatDateTime(r.at)} の記録を選ぶ`}
          checked={sel.isSelected(String(r.id))}
          onChange={() => undefined}
          onClick={(e) => sel.clickRow(i, e.shiftKey)}
        />
        {text === null ? null : <span data-aidd-copy="label">{text}</span>}
      </label>
    ) : (
      <span data-aidd-copy="status">{text === null ? "消せない" : "消せない記録"}</span>
    );

  // 利用者とプラグインは 1 つの列にまとめ、内容の列に幅を残す (どれも短い値なので途中で折らない)。
  const table = () => (
    <table className="table-nowrap" aria-label="監査ログ">
      <thead>
        <tr>
          <th scope="col" className="col-pick">
            <label className="check-hit">
              <input type="checkbox" aria-label="表示中の記録をすべて選ぶ" checked={sel.allVisibleSelected} onChange={sel.toggleAllVisible} />
            </label>
          </th>
          <th scope="col">日時</th>
          <th scope="col">内容</th>
          <th scope="col">利用者とプラグイン</th>
          <th scope="col">結果</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={r.id}>
            <td className="col-pick">{pick(r, i, null)}</td>
            <th scope="row">{formatDateTime(r.at)}</th>
            <td className="cell-wrap">{what(r)}</td>
            <td>
              {auditWho(r).main}
              {auditWho(r).sub === null && r.plugin === null ? null : (
                <span className="cell-sub" data-aidd-copy="value">
                  <Facts items={[auditWho(r).sub, r.plugin]} />
                </span>
              )}
            </td>
            <td>{result(r)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  const cards = () =>
    rows.map((r, i) => (
      <div className="deal-card" key={r.id}>
        <div className="dc-main">
          <span className="dc-title" data-aidd-copy="label">
            <Facts items={[eventLabel(r.event), methodLabel(r.event, r.method) === "—" ? null : methodLabel(r.event, r.method)]} />
          </span>
          <span className="dc-sub" data-aidd-copy="value">
            <Facts items={[formatDateTime(r.at), auditWho(r).main, r.plugin]} />
          </span>
          {pick(r, i, "選ぶ")}
        </div>
        <div className="dc-right">{result(r)}</div>
      </div>
    ));

  return (
    <>
      {/* 見出しの行に、選んだときだけ操作を出す (選ぶ前は帯を置かない)。行の高さは操作のボタンの分を先に取っておき、
          最初の 1 件を選んだときに一覧が下へずれない (続けて押す行が逃げない) ようにする */}
      <div className="audit-list-head" data-selecting={selecting ? "" : undefined}>
        <h2 className="section-heading" ref={headRef} tabIndex={-1}>
          記録
          <span className="count" data-aidd-copy="value">
            {formatInt(rows.length)}件{hasMore ? " (続きあり)" : ""}
          </span>
        </h2>
        {selecting ? (
          <div className="audit-bar" role="region" aria-label="選んだ記録の操作">
            <span data-aidd-copy="status">{formatInt(sel.count)}件を選んでいます</span>
            {tooMany ? (
              <span className="error-msg" data-aidd-copy="field_error_with_recovery">
                一度に消せるのは {formatInt(MAX_AUDIT_DELETE)}件までです。選ぶ数を減らしてください。
              </span>
            ) : null}
            <div className="demo-row">
              <button
                type="button"
                className="btn btn-tertiary"
                onClick={() => {
                  sel.clearSelection();
                  headRef.current?.focus();
                }}
              >
                選択を外す
              </button>
              <button
                type="button"
                className="btn btn-danger-outline"
                disabled={tooMany}
                onClick={() => {
                  setError(null);
                  setConfirm(true);
                }}
              >
                選んだ記録を消す
              </button>
            </div>
          </div>
        ) : null}
      </div>
      <div className="card">
        <ResponsiveList table={table} cards={cards} />
      </div>
      {hasMore ? (
        <div className="demo-row audit-more">
          <BusyButton className="btn btn-secondary" busy={more} busyLabel="読み込んでいます" onClick={onMore}>
            さらに読み込む
          </BusyButton>
        </div>
      ) : null}
      {confirm ? (
        <Modal
          title="選んだ監査ログを消しますか"
          onClose={() => setConfirm(false)}
          closeOnBackdrop={false}
          busy={busy}
          foot={
            <>
              <button type="button" className="btn btn-tertiary" disabled={busy} onClick={() => setConfirm(false)}>
                キャンセル
              </button>
              <BusyButton className="btn btn-danger-solid" busy={busy} busyLabel="消しています" onClick={() => void runDelete()}>
                消す
              </BusyButton>
            </>
          }
        >
          <dl className="def-list">
            <dt>消す記録</dt>
            <dd>
              <span className="num" data-aidd-copy="value">
                {formatInt(sel.count)}
              </span>
              <span className="unit">件</span>
            </dd>
          </dl>
          <div className="caution-panel">
            <p data-aidd-copy="irreversible_warning">消した記録は元に戻せません。「監査ログを消した」という記録が 1 件残ります。</p>
          </div>
          {error === null ? null : <SendFailed error={error} />}
        </Modal>
      ) : null}
    </>
  );
}
