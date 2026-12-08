import { describe, it, expect } from 'vitest'
import { checkBox, totals, presets } from '../../src/lib/box.js'

const truffles = [
  { item_code: 'TRF-COCOA-MOON', item_name: 'Cocoa Moon Truffle', card: 'CARD-TRUFFLE-COCOA-MOON' },
  { item_code: 'TRF-ROSEMARY-TIDE', item_name: 'Rosemary Tide Truffle', card: 'CARD-TRUFFLE-ROSEMARY-TIDE' },
  { item_code: 'TRF-C', item_name: 'Third Truffle', card: 'CARD-TRUFFLE-C' },
  { item_code: 'TRF-D', item_name: 'Fourth Truffle', card: 'CARD-TRUFFLE-D' },
]

describe('checkBox', () => {
  it('accepts six of one type', () => {
    expect(checkBox({ 'TRF-COCOA-MOON': 6 }).ok).toBe(true)
  })
  it('accepts 3 + 3 and 2 + 2 + 2', () => {
    expect(checkBox({ 'TRF-COCOA-MOON': 3, 'TRF-ROSEMARY-TIDE': 3 }).ok).toBe(true)
    expect(checkBox({ 'TRF-COCOA-MOON': 2, 'TRF-ROSEMARY-TIDE': 2, 'TRF-C': 2 }).ok).toBe(true)
  })
  it('needs exactly six', () => {
    const r = checkBox({ 'TRF-COCOA-MOON': 3, 'TRF-ROSEMARY-TIDE': 2 })
    expect(r.ok).toBe(false)
    expect(r.error).toMatch(/six/)
    expect(r.error).toMatch(/1 more/)
  })
  it('says how many too many', () => {
    expect(checkBox({ 'TRF-COCOA-MOON': 7 }).error).toMatch(/1 too many/)
  })
  it('allows at most three types', () => {
    const r = checkBox({ 'TRF-COCOA-MOON': 2, 'TRF-ROSEMARY-TIDE': 2, 'TRF-C': 1, 'TRF-D': 1 })
    expect(r.ok).toBe(false)
    expect(r.error).toMatch(/three/)
  })
  it('ignores zeros', () => {
    expect(checkBox({ 'TRF-COCOA-MOON': 6, 'TRF-ROSEMARY-TIDE': 0 }).types).toBe(1)
  })
})

describe('totals', () => {
  it('adds truffles and one card per type per box', () => {
    const t = totals(
      [
        { boxes: 4, truffles: { 'TRF-COCOA-MOON': 3, 'TRF-ROSEMARY-TIDE': 3 } },
        { boxes: 2, truffles: { 'TRF-COCOA-MOON': 6 } },
      ],
      truffles,
    )
    expect(t.boxes).toBe(6)
    expect(t.truffles['TRF-COCOA-MOON']).toBe(24)
    expect(t.truffles['TRF-ROSEMARY-TIDE']).toBe(12)
    expect(t.cards['CARD-TRUFFLE-COCOA-MOON']).toBe(6)
    expect(t.cards['CARD-TRUFFLE-ROSEMARY-TIDE']).toBe(4)
  })
})

describe('presets', () => {
  it('offers six-of-one, pairs and a trio', () => {
    const p = presets(truffles.slice(0, 3))
    expect(p.map((x) => x.label)).toContain('6 Cocoa Moon')
    expect(p.map((x) => x.label)).toContain('3 Cocoa Moon + 3 Rosemary Tide')
    expect(p.map((x) => x.label)).toContain('2 Cocoa Moon + 2 Rosemary Tide + 2 Third')
  })
})
