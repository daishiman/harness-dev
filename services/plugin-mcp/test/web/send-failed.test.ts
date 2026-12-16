// 送る操作の共通部品が 1 か所 (web/ui.tsx) にあり、画面が写しを持たないこと。
//   - 送ったときの失敗の枠 (SendFailed): 出たときに枠へ focus を移す
//   - 待っている間のボタン (BusyButton): disabled でなく aria-disabled で止め、押したボタンに focus を残す
// 写しは focus の扱い (送るボタンを disabled にすると focus が body に落ちる) を直しても、そこだけ直らずに残る。
// React の部品なので、source の文字列を読んで照らす (test/web/local-runtime-text.test.ts と同じやり方)。
import { describe, expect, it } from "vitest";
import ui from "../../web/ui.tsx?raw";

const sources = import.meta.glob<string>("../../web/**/*.tsx", { query: "?raw", import: "default", eager: true });
const screens = Object.entries(sources).filter(([path]) => !path.endsWith("/web/ui.tsx"));

describe("送ったときの失敗の枠", () => {
  it("SendFailed は、出たときに枠へ focus を移す (tabIndex -1 と、誤りが変わるたびの focus)", () => {
    expect(ui).toMatch(/export function SendFailed/);
    expect(ui).toContain('<div className="caution-panel" data-tone="danger" role="alert" tabIndex={-1} ref={box}>');
    expect(ui).toContain("useEffect(() => box.current?.focus(), [error]);");
  });

  it("失敗の枠 (読み込み・送る) は danger の色で、取り消せない操作の注意 (warning) と見分けられる", () => {
    expect(ui.match(/className="caution-panel" data-tone="danger" role="alert"/g)).toHaveLength(2);
  });

  it("画面は、失敗の文 (message と next) を並べた枠を自分で書かず、SendFailed を使う", () => {
    const copy = /asFailure\((\w+)\)\.message\}\s*\{asFailure\(\1\)\.next\}/;
    expect(screens.length).toBeGreaterThan(10);
    for (const [path, src] of screens) expect(src, path).not.toMatch(copy);
  });
});

describe("待っている間のボタン", () => {
  it("BusyButton は、待っている間を aria-disabled で止め、押しても既定の動き (送信) をさせない", () => {
    expect(ui).toMatch(/export function BusyButton/);
    expect(ui).toContain("disabled={disabled && !busy}");
    expect(ui).toContain("aria-disabled={busy || undefined}");
    expect(ui).toContain("if (busy) e.preventDefault();");
  });

  it("画面は、spinner を入れたボタンを自分で書かず、BusyButton を使う", () => {
    // ボタンの中の spinner は、待っている間の文と一緒に BusyButton だけが描く (`busy ? (<><span className="spinner" …/>文</>) : …` の形)。
    // 文を添えない目印だけの spinner (一覧の行の切り替え中など) は、この形をとらないので対象外
    const copy = /\?\s*\(\s*<>\s*<span className="spinner"/;
    for (const [path, src] of screens) expect(src, path).not.toMatch(copy);
  });
});
