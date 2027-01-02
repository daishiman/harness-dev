// TOTP (RFC 6238) と base32 (RFC 4648)。試験 (workerd) と seed・totp の script (Node) の両方で使うので、
// WebCrypto だけで書く (外部の package に頼らない)。
//
// Better Auth の two-factor は、ランダムな文字列 (32 文字) を「その UTF-8 の bytes」を鍵として使い、
// 認証アプリには同じ bytes を base32 にしたものを otpauth URI の secret として渡す。

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";

export function base32Encode(bytes: Uint8Array): string {
  let bits = 0;
  let value = 0;
  let out = "";
  for (const b of bytes) {
    value = ((value << 8) | b) & 0xffff;
    bits += 8;
    while (bits >= 5) {
      out += ALPHABET[(value >>> (bits - 5)) & 31];
      bits -= 5;
    }
  }
  if (bits > 0) out += ALPHABET[(value << (5 - bits)) & 31];
  return out;
}

export function base32Decode(text: string): Uint8Array {
  const clean = text.replace(/=+$/, "").replace(/\s+/g, "").toUpperCase();
  let bits = 0;
  let value = 0;
  const out: number[] = [];
  for (const ch of clean) {
    const i = ALPHABET.indexOf(ch);
    if (i < 0) throw new Error("base32: invalid character");
    value = ((value << 5) | i) & 0xffff;
    bits += 5;
    if (bits >= 8) {
      out.push((value >>> (bits - 8)) & 0xff);
      bits -= 8;
    }
  }
  return new Uint8Array(out);
}

/** otpauth://totp/...?secret=XXXX から secret (base32) を取り出す。 */
export function secretFromUri(uri: string): string {
  const secret = new URL(uri).searchParams.get("secret");
  if (!secret) throw new Error("otpauth URI に secret がありません");
  return secret;
}

/** HOTP (RFC 4226) の 1 つの値。 */
async function hotp(key: Uint8Array, counter: number, digits: number): Promise<string> {
  const msg = new Uint8Array(8);
  let c = counter;
  for (let i = 7; i >= 0; i--) {
    msg[i] = c & 0xff;
    c = Math.floor(c / 256);
  }
  const k = await crypto.subtle.importKey("raw", key, { name: "HMAC", hash: "SHA-1" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", k, msg));
  const off = mac[mac.length - 1]! & 0x0f;
  const bin =
    ((mac[off]! & 0x7f) << 24) | ((mac[off + 1]! & 0xff) << 16) | ((mac[off + 2]! & 0xff) << 8) | (mac[off + 3]! & 0xff);
  return String(bin % 10 ** digits).padStart(digits, "0");
}

/** base32 の secret から、時刻 at (ミリ秒) の 6 桁の code を作る。 */
export async function totpFromBase32(secret: string, at = Date.now(), step = 30, digits = 6): Promise<string> {
  return hotp(base32Decode(secret), Math.floor(at / 1000 / step), digits);
}

/** 平文の secret (Better Auth が D1 に暗号化して持つ文字列) から、認証アプリに入れる base32 を作る。 */
export function base32OfPlainSecret(plain: string): string {
  return base32Encode(new TextEncoder().encode(plain));
}
