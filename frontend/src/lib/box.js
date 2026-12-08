// The box rules (Mark, 2026-12-08): six truffles of one to three types, one Truffle Card per type.
// The server checks the same rules (wombshine_ops/api/pack.py); this gives instant feedback.
export const PER_BOX = 6
export const MAX_TYPES = 3

export function checkBox(mix) {
  const counts = Object.values(mix || {}).map(Number).filter((n) => n > 0)
  const total = counts.reduce((a, b) => a + b, 0)
  const types = counts.length
  let error = null
  if (!types) error = 'Pick the truffles that went in.'
  else if (types > MAX_TYPES) error = 'A box can hold at most three types of truffle.'
  else if (total < PER_BOX) error = `A box holds six truffles: ${PER_BOX - total} more to go.`
  else if (total > PER_BOX) error = `A box holds six truffles: that's ${total - PER_BOX} too many.`
  return { ok: !error, total, types, error }
}

export function totals(groups, truffleList) {
  const cardOf = Object.fromEntries((truffleList || []).map((t) => [t.item_code, t.card]))
  const out = { boxes: 0, truffles: {}, cards: {} }
  for (const g of groups || []) {
    const n = Number(g.boxes) || 0
    out.boxes += n
    for (const [code, per] of Object.entries(g.truffles || {})) {
      if (!(Number(per) > 0)) continue
      out.truffles[code] = (out.truffles[code] || 0) + per * n
      const card = cardOf[code]
      if (card) out.cards[card] = (out.cards[card] || 0) + n
    }
  }
  return out
}

const short = (t) => t.item_name.replace(/ Truffle$/, '')

export function presets(truffleList) {
  const t = truffleList || []
  const out = t.map((a) => ({ label: `6 ${short(a)}`, truffles: { [a.item_code]: 6 } }))
  for (let i = 0; i < t.length; i++)
    for (let j = i + 1; j < t.length; j++)
      out.push({ label: `3 ${short(t[i])} + 3 ${short(t[j])}`, truffles: { [t[i].item_code]: 3, [t[j].item_code]: 3 } })
  for (let i = 0; i < t.length; i++)
    for (let j = i + 1; j < t.length; j++)
      for (let k = j + 1; k < t.length; k++)
        out.push({
          label: `2 ${short(t[i])} + 2 ${short(t[j])} + 2 ${short(t[k])}`,
          truffles: { [t[i].item_code]: 2, [t[j].item_code]: 2, [t[k].item_code]: 2 },
        })
  return out
}
