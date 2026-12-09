import { describe, expect, it } from 'vitest'
import { helpUrl } from '../../src/lib/help.js'

describe('helpUrl', () => {
  it('opens the handbook page for the job', () => {
    expect(helpUrl('pack')).toBe('/handbook/the-work/6-assembling-boxes')
    expect(helpUrl('delivery')).toBe('/handbook/the-work/2-a-delivery-arrives')
    expect(helpUrl('count')).toBe('/handbook/reference/9-keeping-stock-true')
    expect(helpUrl('home')).toBe('/handbook/the-work/8-the-monday-check')
  })
  it('falls back to the handbook front page', () => {
    expect(helpUrl('recent')).toBe('/handbook')
    expect(helpUrl(undefined)).toBe('/handbook')
  })
})
