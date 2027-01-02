import type { AppEnv } from "../src/env";

declare global {
  namespace Cloudflare {
    interface Env extends AppEnv {}
  }
}

declare module "vitest" {
  export interface ProvidedContext {
    /** repo の根からの path → 今の sha256 (vitest.config.ts の provide)。 */
    paritySources: Record<string, string>;
  }
}

export {};
