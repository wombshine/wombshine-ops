export function qty(n) {
  const v = Math.round(Number(n || 0) * 1000) / 1000
  return Number.isInteger(v) ? String(v) : String(v)
}
export function date(iso) {
  if (!iso) return ''
  const d = new Date(iso + (iso.length === 10 ? 'T00:00:00' : ''))
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}
export function today(offsetDays = 0) {
  const d = new Date()
  d.setDate(d.getDate() + offsetDays)
  return d.toISOString().slice(0, 10)
}
export function labelsUrl(labels, copies = 1) {
  const batches = [...new Set((labels || []).map((l) => l.batch))].join(',')
  return `/ops_labels?batches=${encodeURIComponent(batches)}&copies=${copies}`
}
