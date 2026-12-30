// node tests/quick-check.mjs [-v]   measures the quick check on tests/prompts.txt
import { readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { copyFileSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
const here = dirname(fileURLToPath(import.meta.url)), hooks = join(here, '../skills/every-skill/hooks')
const tmp = mkdtempSync(join(tmpdir(), 'qc-'))
writeFileSync(join(tmp, 'package.json'), '{"type":"module"}')
for (const f of ['match.js', 'guides.js']) copyFileSync(join(hooks, f), join(tmp, f))
const { find } = await import(pathToFileURL(join(tmp, 'match.js')))
const show = process.argv.includes('-v')
const load = f => readFileSync(join(here, f), 'utf8').split(/\r?\n/).filter(l => l && l[0] !== '#').map(l => l.split(' | '))
for (const f of ['prompts.txt', 'prompts-2.txt', 'prompts-3.txt']) {
  let first = 0, listed = 0, silent = 0, tasks = 0, quiet = 0, missed = 0
  for (const [p, want] of load(f)) {
    const got = find(p), names = got.map(g => g.name), text = got.map(g => g.name + ' ' + g.score.toFixed(1)).join(', ')
    if (want === '-') { quiet++; if (!got.length) silent++; else if (show) console.log('  NOT SILENT', p, '->', text); continue }
    tasks++
    const ok = want.split(', ')
    if (ok.includes(names[0])) first++
    if (names.some(g => ok.includes(g))) listed++
    else { if (!got.length) missed++; if (show) console.log('  MISSED', p, '->', text || 'silent', '| want', want) }
  }
  console.log(`${f}: right guide listed ${listed}/${tasks} (first ${first}), wrong guides only ${tasks - listed - missed}, silent by mistake ${missed}, correctly silent ${silent}/${quiet}`)
}
const all = load('prompts.txt'), t = performance.now()
for (let i = 0; i < 1000; i++) find(all[i % all.length][0])
console.log(`${((performance.now() - t) / 1000).toFixed(3)} ms per prompt`)
