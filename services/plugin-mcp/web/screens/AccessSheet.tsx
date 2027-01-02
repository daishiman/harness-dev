// 使える人 (または使えるプラグイン) を選ぶ sheet (T08 の権限の編集)。
//
// 権限は「プラグイン × 人」の組だが、決めるときの問いは片方の軸に固定される:
//   - プラグインの詳細から開く: 「このプラグインを、誰が使えるか」(行は人)
//   - 利用者の一覧から開く:     「この人は、どのプラグインを使えるか」(行はプラグイン)
// どちらも縦 1 列のリストで、横に送らずに全部を見渡せる (格子は列が増えるほど横に送るしかなかった)。
//
// 編集は sheet の中 (desired) だけで行い、「反映する」で差分を API へ 1 回で送る。API は D1 の batch で全部を処理し、
// 1 件でも失敗したら何も変えない (編集は残し、sheet の中に理由を出す)。取り消しは元に戻せるので確認を挟まず、
// toast に「元に戻す」を置く。反映していない変更があるまま閉じようとしたときだけ、破棄してよいかを 1 回聞く。

import { useEffect, useId, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import { PREP_TEXT } from "../../src/mcp/prep-text.ts";
import { api, MAX_BULK } from "../api.ts";
import type { GrantsView } from "../api.ts";
import { PrepText, RevokedPermissionText } from "../components/prep-text.tsx";
import { formatInt } from "../format.ts";
import {
  diffGrid,
  diffSize,
  grantSet,
  gridKey,
  invertBulk,
  matchesQuery,
  overLimit,
  personLabel,
  rebaseGrid,
  setKeys,
  sortUsers,
  splitByInitial,
  toggleKey,
} from "../logic.ts";
import type { GridDiff } from "../logic.ts";
import { Badge, BusyButton, EmptyState, Facts, Modal, Num, SendFailed, useToast } from "../ui.tsx";

export type SheetFocus = { kind: "plugin"; slug: string } | { kind: "user"; userId: string };

interface Row {
  key: string;
  title: string;
  facts: (string | null)[];
  /** 補足を 2 行で切るか (プラグインの説明は長い) */
  clamp: boolean;
  search: (string | null)[];
  badges: ReactNode;
}

const COLLATOR = new Intl.Collator("ja");

/** 軸に沿った行。人は所属 → 名前の順、プラグインは名前の順 (一覧から外れたものは API が拒むので出さない)。 */
function rowsFor(view: GrantsView, kind: SheetFocus["kind"], id: string): Row[] {
  if (kind === "plugin") {
    return sortUsers(view.users).map((u) => ({
      key: gridKey(u.id, id),
      title: personLabel(u),
      facts: u.name === null ? [u.org ?? "名前と所属が未登録"] : [u.org ?? "所属が未登録", u.email],
      clamp: false,
      search: [u.name, u.org, u.email],
      badges: (
        <>
          {u.role === "admin" ? <Badge tone="tag">管理者</Badge> : null}
          {u.status === "suspended" ? <Badge tone="warning">! 停止中</Badge> : null}
        </>
      ),
    }));
  }
  return view.plugins
    .filter((p) => p.inCatalog)
    .sort((a, b) => COLLATOR.compare(a.name, b.name))
    .map((p) => ({
      key: gridKey(id, p.slug),
      title: p.name,
      facts: [p.description === "" ? null : p.description],
      clamp: true,
      search: [p.name, p.slug, p.description],
      badges: p.published ? null : <Badge tone="closed">非公開</Badge>,
    }));
}

function axisSet(view: GrantsView, keys: readonly string[]): Set<string> {
  const all = grantSet(view.grants);
  return new Set(keys.filter((k) => all.has(k)));
}

/** 反映の結果の文。人の軸は「人」、プラグインの軸は「件」で数える。 */
function resultMessage(subject: string, unit: "人" | "件", granted: number, revoked: number): string {
  const g = `${formatInt(granted)}${unit}${unit === "人" ? "に付与" : "を付与"}`;
  const r = `${formatInt(revoked)}${unit}${unit === "人" ? "から取り消し" : "を取り消し"}`;
  if (granted > 0 && revoked > 0) return `${subject}: ${g}し、${r}ました`;
  return granted > 0 ? `${subject}: ${g}しました` : `${subject}: ${r}ました`;
}

interface Props {
  view: GrantsView;
  focus: SheetFocus;
  onClose: () => void;
  /** 反映した後 (と、その「元に戻す」の後) に呼ぶ。親が一覧を読み直す */
  onChanged: () => void;
}

export function AccessSheet({ view, focus, onClose, onChanged }: Props) {
  const toast = useToast();
  const searchId = useId();
  const allId = useId();
  const kind = focus.kind;
  const id = focus.kind === "plugin" ? focus.slug : focus.userId;

  const plugin = kind === "plugin" ? view.plugins.find((p) => p.slug === id) : undefined;
  const user = kind === "user" ? view.users.find((u) => u.id === id) : undefined;
  const subject = plugin?.name ?? (user === undefined ? id : personLabel(user));
  const unit = kind === "plugin" ? "人" : "件";
  const title = kind === "plugin" ? `${subject} を使える人` : `${subject} が使えるプラグイン`;

  const rows = useMemo(() => rowsFor(view, kind, id), [view, kind, id]);
  const keys = useMemo(() => rows.map((r) => r.key), [rows]);

  const [initial] = useState(() => axisSet(view, keys));
  const [original, setOriginal] = useState<ReadonlySet<string>>(initial);
  const [desired, setDesired] = useState<ReadonlySet<string>>(initial);
  const latest = useRef({ original, desired });
  latest.current = { original, desired };

  // 親が読み直したら (別の操作の「元に戻す」など)、まだ反映していない編集を新しい値に載せ直す
  useEffect(() => {
    const next = axisSet(view, keys);
    const { original: o, desired: d } = latest.current;
    const ids = new Set(view.users.map((u) => u.id));
    const live = new Set(view.plugins.filter((p) => p.inCatalog).map((p) => p.slug));
    setDesired(rebaseGrid(o, d, next, ids, live));
    setOriginal(next);
  }, [view, keys]);

  const [query, setQuery] = useState("");
  const visible = useMemo(() => rows.filter((r) => matchesQuery(r.search, query)), [rows, query]);
  // 並びは開いた時点の「付いていたもの」で分け、開いている間は動かさない (押した行が飛ぶと次の行がずれる)
  const groups = splitByInitial(visible, (r) => initial.has(r.key));
  const visibleKeys = visible.map((r) => r.key);
  const onCount = visibleKeys.filter((k) => desired.has(k)).length;
  const allOn = visibleKeys.length > 0 && onCount === visibleKeys.length;
  const someOn = onCount > 0 && !allOn;
  const allRef = useRef<HTMLInputElement | null>(null);
  useEffect(() => {
    if (allRef.current !== null) allRef.current.indeterminate = someOn;
  }, [someOn]);

  const diff = useMemo(() => diffGrid(original, desired), [original, desired]);
  const pending = diffSize(diff);
  const tooMany = overLimit(pending, MAX_BULK);

  const [stage, setStage] = useState<"edit" | "discard">("edit");
  const [busy, setBusy] = useState(false);
  const [sendError, setSendError] = useState<unknown>(null);
  const backRef = useRef<HTMLButtonElement | null>(null);
  const closeRef = useRef<HTMLButtonElement | null>(null);
  const stageSeen = useRef(stage);
  useEffect(() => {
    if (stage === stageSeen.current) return;
    stageSeen.current = stage;
    (stage === "discard" ? backRef : closeRef).current?.focus();
  }, [stage]);

  const requestClose = () => {
    if (busy) return;
    if (stage === "discard") setStage("edit");
    else if (pending === 0) onClose();
    else setStage("discard");
  };

  const undo = async (inv: GridDiff) => {
    try {
      await api.bulk(inv.grant, inv.revoke);
      toast.show({ tone: "success", message: "反映を元に戻しました" });
    } catch (e) {
      toast.fail(e);
    } finally {
      onChanged();
    }
  };

  const submit = async () => {
    setBusy(true);
    setSendError(null);
    try {
      const r = await api.bulk(diff.grant, diff.revoke);
      if (r.granted.length + r.revoked.length === 0) {
        toast.show({ tone: "success", message: "変わった組はありませんでした", sub: "既に同じ状態になっていました。" });
      } else {
        toast.show({
          tone: "success",
          message: resultMessage(subject, unit, r.granted.length, r.revoked.length),
          sub: "次の MCP の呼び出しから効きます。",
          action: { label: "元に戻す", run: () => void undo(invertBulk(r)) },
        });
      }
      onChanged();
      onClose();
    } catch (e) {
      // 1 件でも失敗したらサーバーは何も変えていない。編集は残し、sheet の中で理由を出す
      setSendError(e);
      setBusy(false);
    }
  };

  const changeBadge = (key: string) => {
    const on = desired.has(key);
    if (on === original.has(key)) return null;
    return on ? <Badge tone="active">+ 付与予定</Badge> : <Badge tone="warning">− 取消予定</Badge>;
  };

  const renderRow = (r: Row) => (
    <li key={r.key}>
      <label className="sheet-row">
        <input
          type="checkbox"
          checked={desired.has(r.key)}
          disabled={busy}
          onChange={() => setDesired((d) => toggleKey(d, r.key))}
        />
        <span className="sheet-row-main">
          <span className="sheet-row-title" data-aidd-copy="label">
            {r.title}
          </span>
          {r.facts.some((f) => f !== null) ? (
            <span className={r.clamp ? "sheet-row-sub cell-clamp" : "sheet-row-sub"} data-aidd-copy="value">
              <Facts items={r.facts} />
            </span>
          ) : null}
        </span>
        <span className="sheet-row-badges">
          {r.badges}
          {changeBadge(r.key)}
        </span>
      </label>
    </li>
  );

  const groupLabels =
    kind === "plugin" ? (["いま使える人", "ほかの人"] as const) : (["いま使えるプラグイン", "ほかのプラグイン"] as const);

  const context: ReactNode[] = [];
  if (plugin !== undefined && !plugin.published) {
    context.push(
      <div className="caution-panel" key="unpublished">
        <p data-aidd-copy="next_action">このプラグインは非公開です。選んだ人も、公開するまでは使えません。</p>
      </div>,
    );
  }
  if (user !== undefined) {
    if (user.status === "suspended") {
      context.push(
        <div className="caution-panel" key="suspended">
          <p data-aidd-copy="next_action">この人は停止中です。選んだプラグインも、再開するまでは使えません。</p>
        </div>,
      );
    }
    if (user.name === null || user.org === null) {
      context.push(
        <div className="caution-panel" key="profile">
          <p data-aidd-copy="next_action">名前か所属が未登録です。付けてよい人かを確かめてから選んでください。</p>
        </div>,
      );
    }
  }

  const foot =
    stage === "discard" ? (
      <>
        <button type="button" className="btn btn-secondary" ref={backRef} onClick={() => setStage("edit")}>
          編集に戻る
        </button>
        <button type="button" className="btn btn-danger-outline" onClick={onClose}>
          破棄して閉じる
        </button>
      </>
    ) : (
      <>
        <span className="sheet-summary" data-aidd-copy="status" aria-live="polite">
          {pending === 0 ? "変更はありません" : `付与 ${formatInt(diff.grant.length)}・取消 ${formatInt(diff.revoke.length)}`}
        </span>
        <button type="button" className="btn btn-secondary" ref={closeRef} disabled={busy} onClick={requestClose}>
          閉じる
        </button>
        <BusyButton
          className="btn btn-primary"
          busy={busy}
          busyLabel="反映しています"
          disabled={pending === 0 || tooMany}
          onClick={() => void submit()}
        >
          反映する
        </BusyButton>
      </>
    );

  return (
    <Modal title={title} onClose={requestClose} closeOnBackdrop={false} busy={busy} foot={foot} variant="access-sheet">
      {stage === "discard" ? (
        <>
          <p data-aidd-copy="irreversible_warning">反映していない変更があります。破棄すると、選んだ内容は保存されません。</p>
          <dl className="def-list">
            <dt>付与</dt>
            <dd>
              <Num value={diff.grant.length} />
              <span className="unit">{unit}</span>
            </dd>
            <dt>取消</dt>
            <dd>
              <Num value={diff.revoke.length} />
              <span className="unit">{unit}</span>
            </dd>
          </dl>
        </>
      ) : (
        <>
          {user !== undefined ? (
            <p className="sheet-who" data-aidd-copy="value">
              <Facts items={[user.org ?? "所属が未登録", user.name === null ? null : user.email]} />
            </p>
          ) : null}
          {context}
          <div className="field">
            <label htmlFor={searchId}>{kind === "plugin" ? "人を探す" : "プラグインを探す"}</label>
            <input
              id={searchId}
              type="search"
              value={query}
              placeholder={kind === "plugin" ? "名前・所属・メールアドレスの一部" : "名前・説明の一部"}
              autoComplete="off"
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          {visible.length === 0 ? null : (
            <label className="sheet-row sheet-all" htmlFor={allId}>
              <input
                id={allId}
                ref={allRef}
                type="checkbox"
                checked={allOn}
                disabled={busy}
                onChange={() => setDesired((d) => setKeys(d, visibleKeys, !allOn))}
              />
              <span className="sheet-row-main">
                <span className="sheet-row-title" data-aidd-copy="label">
                  {query.trim() === "" ? "すべて" : "表示中のすべて"} ({formatInt(visibleKeys.length)}
                  {unit})
                </span>
              </span>
            </label>
          )}
          <div className="sheet-scroll">
            {visible.length === 0 ? (
              <EmptyState title="当てはまるものがありません">
                <p data-aidd-copy="next_action">語を変えるか、消してからもう一度探してください。</p>
              </EmptyState>
            ) : (
              [groups.initial, groups.rest].map((list, i) =>
                list.length === 0 ? null : (
                  <section key={groupLabels[i]} className="sheet-group">
                    <h3 className="sheet-group-title">
                      {groupLabels[i]}
                      <span className="count" data-aidd-copy="value">
                        {formatInt(list.length)}
                        {unit}
                      </span>
                    </h3>
                    <ul className="sheet-list">{list.map(renderRow)}</ul>
                  </section>
                ),
              )
            )}
          </div>
          {diff.revoke.length > 0 ? (
            <div className="caution-panel">
              <p data-aidd-copy="irreversible_warning">
                <RevokedPermissionText />
              </p>
              <p data-aidd-copy="irreversible_warning">
                <PrepText text={PREP_TEXT.cleanup} />
              </p>
            </div>
          ) : null}
          {tooMany ? (
            <div className="caution-panel" role="alert">
              <p data-aidd-copy="field_error_with_recovery">
                一度に反映できるのは{formatInt(MAX_BULK)}件までです。変更を減らしてから反映してください。
              </p>
            </div>
          ) : null}
          {sendError === null ? null : <SendFailed error={sendError} note="画面の変更は残っています。" />}
        </>
      )}
    </Modal>
  );
}
