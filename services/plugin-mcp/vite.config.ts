import { cloudflare } from "@cloudflare/vite-plugin";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), cloudflare()],
  // pnpm bundles が作る runtime pack (build/public/_runtime/) を static assets として配る。
  // 直には返さず、Worker の /_runtime/ の route が token と権限を確かめてから ASSETS で読む。
  publicDir: "build/public",
  server: { port: 5173, strictPort: true },
});
