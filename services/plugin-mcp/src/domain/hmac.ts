// 署名付きの小さな token (consent の取引・continuation)。形は `base64url(JSON).base64url(HMAC-SHA256)`。
// purpose を署名の対象に含めるので、用途の違う token を取り違えて受け付けることはない。

const encoder = new TextEncoder();
const keyCache = new Map<string, Promise<CryptoKey>>();

function hmacKey(secret: string): Promise<CryptoKey> {
  let key = keyCache.get(secret);
  if (!key) {
    key = crypto.subtle.importKey("raw", encoder.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, [
      "sign",
      "verify",
    ]);
    keyCache.set(secret, key);
  }
  return key;
}

export function base64urlEncode(bytes: Uint8Array): string {
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function base64urlDecode(text: string): Uint8Array | null {
  if (!/^[A-Za-z0-9_-]*$/.test(text)) return null;
  try {
    const bin = atob(text.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((text.length + 3) % 4));
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  } catch {
    return null;
  }
}

export async function signToken(secret: string, purpose: string, payload: unknown): Promise<string> {
  const body = base64urlEncode(encoder.encode(JSON.stringify(payload)));
  const sig = await crypto.subtle.sign("HMAC", await hmacKey(secret), encoder.encode(`${purpose}.${body}`));
  return `${body}.${base64urlEncode(new Uint8Array(sig))}`;
}

/** 署名が合えば payload を返す。形が崩れている・署名が違うときは null。期限の判定は呼び出し側で行う。 */
export async function verifyToken<T>(secret: string, purpose: string, token: string): Promise<T | null> {
  const dot = token.indexOf(".");
  if (dot <= 0 || dot !== token.lastIndexOf(".")) return null;
  const body = token.slice(0, dot);
  const sig = base64urlDecode(token.slice(dot + 1));
  if (!sig) return null;
  // crypto.subtle.verify は一定時間で比べる。
  const ok = await crypto.subtle.verify("HMAC", await hmacKey(secret), sig, encoder.encode(`${purpose}.${body}`));
  if (!ok) return null;
  const raw = base64urlDecode(body);
  if (!raw) return null;
  try {
    return JSON.parse(new TextDecoder().decode(raw)) as T;
  } catch {
    return null;
  }
}

/** SHA-256 の hex。token の相関 id (先頭16文字) や本文の hash に使う。 */
export async function sha256Hex(text: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", encoder.encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
