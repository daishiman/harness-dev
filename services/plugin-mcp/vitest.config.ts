import path from "node:path";
import { cloudflareTest, readD1Migrations } from "@cloudflare/vitest-plugin";
import { defineConfig } from "vitest/config";
import { paritySourceHashes } from "./scripts/parity-sources.ts";

export default defineConfig(async () => {
  const migrations = await readD1Migrations(path.join(import.meta.dirname, "migrations"));
  return {
    plugins: [
      cloudflareTest({
        main: "./src/index.ts",
        wrangler: { configPath: "./wrangler.jsonc" },
        miniflare: {
          bindings: {
            TEST_MIGRATIONS: migrations,
            PUBLIC_ORIGIN: "http://localhost:5173",
            ALLOW_PASSWORD_LOGIN: "true",
            BETTER_AUTH_SECRET: "test-only-better-auth-secret-0123456789abcdef",
            CONTINUATION_SECRET: "test-only-continuation-secret-0123456789abcdef",
          },
        },
      }),
    ],
    test: {
      include: ["test/**/*.test.ts"],
      setupFiles: ["./test/apply-migrations.ts"],
      // 照合の正解 (fixtures.json) を作ったときの移植元の hash と比べる今の hash。
      // Worker の中からは repo のファイルを読めないので、Node 側で求めて渡す (test/parity/sources.test.ts)。
      provide: { paritySources: paritySourceHashes(path.join(import.meta.dirname, "../..")) },
    },
  };
});
