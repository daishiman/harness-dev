// MCP 呼び出しの回数制限 (T05)。D1 より前に呼び、超えた要求は D1 に触れずに断る。
// 鍵は users.id (内部 ID)。email や token は鍵にしない。

/**
 * 制限内なら true。binding が無い・例外が出たときは false (fail closed)。
 * Workers Rate Limiting は location ごとの近似値なので、厳密な上限ではなく濫用の歯止めとして使う。
 */
export async function withinRateLimit(limiter: RateLimit | undefined, key: string): Promise<boolean> {
  if (!limiter) return false;
  try {
    const { success } = await limiter.limit({ key });
    return success === true;
  } catch (e) {
    console.error("rate limit failed", e instanceof Error ? e.name : typeof e);
    return false;
  }
}
