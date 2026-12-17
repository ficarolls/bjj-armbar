// The fighters: meshes, skin weights, motion and skeleton, packed into one gzip file by tools/body/pack.py
import packed from './data/fight.bin'
const T = { int8: Int8Array, uint8: Uint8Array, int16: Int16Array, uint16: Uint16Array, float32: Float32Array }
export async function loadFight() {
  const buf = await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), n = new DataView(buf).getUint32(0, true), meta = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), base = 4 + n + (4 - n % 4) % 4, A = {}
  for (const [k, h] of Object.entries(meta.arrays)) {
    const C = T[h.t], len = h.s.reduce((a, b) => a * b, 1); let a
    if (C.BYTES_PER_ELEMENT === 2) { const b = new Uint8Array(buf, base + h.o, len * 2), o = new Uint8Array(len * 2); for (let i = 0; i < len; i++) { o[2 * i] = b[i]; o[2 * i + 1] = b[len + i] } a = new C(o.buffer) } else a = new C(buf.slice(base + h.o, base + h.o + len * C.BYTES_PER_ELEMENT))
    if (h.d) { const row = len / h.s[0]; for (let i = row; i < len; i++) a[i] += a[i - row] }
    if (h.k) { const f = new Float32Array(len); for (let i = 0; i < len; i++) f[i] = a[i] * h.k; a = f }
    a.shape = h.s; A[k] = a
  }
  return { meta, A }
}
