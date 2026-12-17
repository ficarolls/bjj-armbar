// node tools/plan.mjs: writes the clock of the film (src/plan.js) to film/out/plan.json for the sound
import { build } from 'esbuild'
import { mkdirSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
process.chdir(fileURLToPath(new URL('..', import.meta.url)))
const js = (await build({ entryPoints: ['src/plan.js'], bundle: true, write: false, format: 'esm', loader: { '.json': 'json' } })).outputFiles[0].contents
const { CUT, VOICE, TAPS, TAPS2, TAP3, UI, B, DUR } = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'))
mkdirSync('film/out', { recursive: true }); writeFileSync('film/out/plan.json', JSON.stringify({ CUT, VOICE, TAPS, TAPS2, TAP3, UI, B, DUR }))
