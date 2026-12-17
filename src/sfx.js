// Sounds of the page. They are decoded after the first touch and never play by themselves.
import tap from './sfx/tap.mp3'
import dye from './sfx/dye.mp3'
import grab from './sfx/grab.mp3'
import snap from './sfx/snap.mp3'
import tick from './sfx/tick.mp3'
import lens from './sfx/lens.mp3'
import slip from './sfx/slip.mp3'
import stretch from './sfx/stretch.mp3'

const files = { tap, dye, grab, snap, tick, lens, slip, stretch }, buf = {}
let ctx
export function sfx(name, gain = 1, wait = 0) {
  sfx.log?.(name, gain); if (sfx.off || !ctx || !buf[name]) return
  const s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = buf[name]; g.gain.value = gain * 0.6; s.connect(g).connect(ctx.destination); s.start(ctx.currentTime + wait)
}
sfx.off = false
sfx.wake = () => {
  if (ctx) { if (ctx.state === 'suspended') ctx.resume(); return }
  try {
    ctx = new AudioContext()
    for (const [k, url] of Object.entries(files)) ctx.decodeAudioData(Uint8Array.from(atob(url.split(',')[1]), c => c.charCodeAt(0)).buffer).then(b => { buf[k] = b }, () => {})
  } catch { sfx.off = true }
}
