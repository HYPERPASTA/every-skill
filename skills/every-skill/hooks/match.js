// Finds the guides that fit a prompt by comparing words. No AI, no files, no network.
import { GUIDES } from './guides.js'

const STOP = new Set(('a an the and or but if of to in on at by for from with without as is are was were be been it its this that these those ' +
  'i im me my we our you your he she they them their so do does did doesnt dont cant can could would should will just not no yes ok ' +
  'please want need help get got have has had give make made let us some any all more most very really too also than then there here ' +
  'when where who whom what how why into out up down over about after before while again only own same other one two first new use using ' +
  'used user users work working thing things something task tasks like go going im ive id keep keeps every each ' +
  'which great thanks thank nice cool sorry hello morning evening night never mind maybe continue done else lets once twice already yet still ' +
  'sure sounds seems spell forgot necessary someone somebody everyone people person put back both few lot bit much many off way really today ' +
  'tomorrow yesterday now later soon wait happen happened know think mean means see saw said says tell told claude course actually instead').split(' '))

// These count, but cannot open a guide without a more telling word beside them.
const WEAK = 'show save quick second finish file time change add write fix turn find check good best better page question answer option first ' +
  'last number start stop end big small long short right left look read run open close set tell say ask try name old idea type part point ' +
  'word text line day week year explain talk sound company service product game computer world window server build create plan safe true wrong fail pay break simple group side level move remove test team post'

export function stem(w) {
  if (w.length > 5) w = w.replace(/(ations?|ings?|ers?|ed|ly)$/, '')
  if (w.length > 3) w = w.replace(/ies$/, 'y').replace(/([^s])s$/, '$1')
  return w.length > 4 ? w.replace(/e$/, '').replace(/([b-df-hj-np-tv-z])\1$/, '$1') : w
}

export function words(text) {
  const t = text.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f'’]/g, '')
  return [...new Set((t.match(/[\p{L}\p{N}]+(?:[+#]+|\.(?=js|md|io)\p{L}+)?/gu) ?? []).filter(w => w.length > 1 && !STOP.has(w) && !/^\d+$/.test(w)).map(stem))]
}

const weak = new Set(words(WEAK))

// word -> [guide number, weight]; name, purpose and everyday words count more than the author's description
const INDEX = new Map()
GUIDES.forEach(([, name, when, extra, desc], i) => {
  const w = new Map()
  for (const [text, weight] of [[desc, 0.35], [when, 1], [extra, 1.25], [name.replaceAll('-', ' '), 1.25]])
    for (const t of words(text)) w.set(t, Math.max(weight, w.get(t) ?? 0))
  for (const [t, weight] of w) INDEX.has(t) ? INDEX.get(t).push([i, weight]) : INDEX.set(t, [[i, weight]])
})

export const LIMIT = 4.2

export function find(prompt, max = 3) {
  const text = prompt.replace(/<pasted_content[\s\S]*?<\/pasted_content[^>]*>/g, ' ').replace(/```[\s\S]*?```/g, ' ')
  const score = new Map(), strong = new Set()
  for (const t of words(text.length > 900 ? text.slice(0, 600) + ' ' + text.slice(-300) : text)) {
    const hits = INDEX.get(t)
    if (!hits) continue
    const mass = hits.reduce((s, [, w]) => s + w, 0)
    const rare = Math.log(1 + GUIDES.length / (0.5 + mass))
    for (const [i, w] of hits) {
      score.set(i, (score.get(i) ?? 0) + w * rare)
      if (w >= 1 && !weak.has(t)) strong.add(i)
    }
  }
  const all = [...score].filter(([i]) => strong.has(i)).sort((a, b) => b[1] - a[1])
  if (!all.length || all[0][1] < LIMIT) return []
  return all.filter(([, s]) => s >= Math.max(LIMIT * 0.7, all[0][1] * 0.5)).slice(0, max)
    .map(([i, s]) => ({ category: GUIDES[i][0], name: GUIDES[i][1], when: GUIDES[i][2], score: s }))
}
