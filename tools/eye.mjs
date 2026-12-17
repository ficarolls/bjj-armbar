// node tools/eye.mjs <out folder> '[{"name":"a","t":1}, ...]' [live]   pictures of single moments, for looking while working
import { build } from 'esbuild'
import { chromium } from 'playwright-core'
import { createServer } from 'node:http'
import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
process.chdir(fileURLToPath(new URL('..', import.meta.url)))
const [dir, list, mode] = process.argv.slice(2); mkdirSync(dir, { recursive: true })
const js = (await build({ entryPoints: ['film/look.js'], bundle: true, write: false, format: 'esm', target: 'es2022', loader: { '.bin': 'binary', '.webp': 'dataurl', '.json': 'json' } })).outputFiles[0].text
const s = createServer((q, r) => { if (q.url.endsWith('.js')) { r.setHeader('content-type', 'text/javascript'); return r.end(js) } r.setHeader('content-type', 'text/html'); r.end('<!doctype html><body style="margin:0"><canvas id="gl"></canvas><script type="module" src="/look.js"></script>') }).listen(0); await new Promise(r => s.on('listening', r))
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force-color-profile=srgb'] }), p = await b.newPage({ viewport: { width: 1600, height: 1600 } })
p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|favicon|X4008/.test(m.text())) console.log(`[${m.type()}]`, m.text().slice(0, 2500)) }); p.on('pageerror', e => console.log('[pageerror]', e.stack.slice(0, 1500)))
await p.goto(`http://127.0.0.1:${s.address().port}/?${mode || ''}`); await p.waitForFunction(() => window.ready, null, { timeout: 60000 })
for (const o of JSON.parse(list)) { await p.evaluate(o => look(o), o); await p.locator('#gl').screenshot({ path: `${dir}/${o.name}.jpg`, type: 'jpeg', quality: 92 }) }
await b.close(); s.close()
