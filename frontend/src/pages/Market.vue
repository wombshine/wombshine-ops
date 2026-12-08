<template>
  <Done v-if="result" :result="result" @again="reset" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <div class="grid grid-cols-2 gap-2" role="tablist">
      <button v-for="t in tabs" :key="t.key" type="button" role="tab" :aria-selected="tab === t.key"
        class="h-11 rounded-lg border text-base font-medium" :class="tab === t.key ? 'border-outline-gray-5 bg-surface-gray-9 text-white' : 'border-outline-gray-2 bg-white'"
        @click="tab = t.key">{{ t.label }}</button>
    </div>

    <label class="block text-sm text-ink-gray-7">Market or festival
      <input v-model="market" type="text" list="markets" placeholder="e.g. Brighton Open Market" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2" /></label>
    <datalist id="markets"><option v-for="m in recentMarkets" :key="m" :value="m" /></datalist>

    <template v-if="tab === 'out'">
      <p class="text-sm text-ink-gray-6">Only needed when stock is away overnight (festivals). For a one-day market you can skip this and just record what was used afterwards.</p>
      <Section title="Taking">
        <div v-for="p in products" :key="p.item_code" class="flex items-center justify-between gap-2 py-2">
          <span class="text-base">{{ p.item_name }}<span class="block text-xs text-ink-gray-6">{{ fmt.qty(p.in_stock) }} at home</span></span>
          <Stepper v-model="p.take" :min="0" :label="p.item_name" />
        </div>
      </Section>
      <BigButton :busy="busy" :disabled="!market || !products.some((p) => p.take > 0)" @click="goOut">Off to the market</BigButton>
    </template>

    <template v-else>
      <p v-if="away.length" class="text-sm text-ink-gray-7">Away at the market now: {{ away.map((a) => `${fmt.qty(a.qty)} ${a.item_name}`).join(', ') }}.</p>
      <Section v-for="p in products" :key="p.item_code" :title="p.item_name">
        <div class="space-y-2">
          <div class="flex items-center justify-between"><span class="text-base">Sold (card and cash)</span><Stepper v-model="p.sold" :min="0" label="sold" /></div>
          <div class="flex items-center justify-between"><span class="text-base">Given away or tasters</span><Stepper v-model="p.given_away" :min="0" label="given away" /></div>
          <div class="flex items-center justify-between"><span class="text-base">Spoiled</span><Stepper v-model="p.spoiled" :min="0" label="spoiled" /></div>
        </div>
      </Section>
      <label v-if="away.length" class="flex items-center gap-3 text-base"><input v-model="stillAway" type="checkbox" class="h-5 w-5" /> Stock stays at the festival overnight</label>
      <p v-if="away.length && !stillAway" class="text-sm text-ink-gray-6">Whatever is left at the market comes back into Finished Goods.</p>
      <BigButton :busy="busy" :disabled="!market" @click="after">Record the market</BigButton>
    </template>
  </div>
</template>
<script setup>
import { onMounted, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import BigButton from '@/components/BigButton.vue'
import Stepper from '@/components/Stepper.vue'
import Done from '@/components/Done.vue'
import { get, post } from '@/lib/api.js'
import * as fmt from '@/lib/format.js'

const tabs = [{ key: 'after', label: 'After a market' }, { key: 'out', label: 'Off to a market' }]
const tab = ref('after'), market = ref(localStorage.getItem('ops.market') || ''), stillAway = ref(false)
const products = ref([]), away = ref([]), result = ref(null), error = ref(''), busy = ref(false)
const recentMarkets = JSON.parse(localStorage.getItem('ops.markets') || '[]')
function remember() {
  localStorage.setItem('ops.market', market.value)
  localStorage.setItem('ops.markets', JSON.stringify([market.value, ...recentMarkets.filter((m) => m !== market.value)].slice(0, 8)))
}
async function load() {
  try {
    products.value = (await get('used.get_products')).map((p) => ({ ...p, take: 0, sold: 0, given_away: 0, spoiled: 0 }))
    away.value = (await get('used.get_market_stock')).items
  } catch (e) { error.value = e.message }
}
async function goOut() {
  busy.value = true; error.value = ''
  try {
    result.value = await post('used.off_to_market', { market: market.value, lines: products.value.filter((p) => p.take > 0).map((p) => ({ item_code: p.item_code, qty: p.take })) })
    remember()
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
async function after() {
  busy.value = true; error.value = ''
  try {
    result.value = await post('used.after_market', {
      market: market.value, still_away: stillAway.value ? 1 : 0,
      lines: products.value.map((p) => ({ item_code: p.item_code, sold: p.sold, given_away: p.given_away, spoiled: p.spoiled })),
    })
    remember()
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
function reset() { result.value = null; stillAway.value = false; load() }
onMounted(load)
</script>
