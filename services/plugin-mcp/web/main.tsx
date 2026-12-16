// 管理 UI の入口。index.html の <div id="root"> に App を描く。
import "./index.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App.tsx";

async function start(): Promise<void> {
  // 開発のときだけ、?fixture=admin|member で見本のデータを使えるようにする (web/dev-fixture.ts)。
  // import を DEV の分岐の中に置くのは、本番の build でこの分岐ごと消し、見本のデータを dist に入れないため。
  if (import.meta.env.DEV) {
    const { installDevFixture } = await import("./dev-fixture.ts");
    installDevFixture();
  }
  const root = document.getElementById("root");
  if (root !== null) {
    createRoot(root).render(
      <StrictMode>
        <App />
      </StrictMode>,
    );
  }
}

void start();
