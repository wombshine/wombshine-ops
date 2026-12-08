<template>
  <Done v-if="result" :result="result" @again="reset" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <div class="grid grid-cols-2 gap-2" role="tablist">
      <button v-for="t in tabs" :key="t.key" type="button" role="tab" :aria-selected="tab === t.key"
        class="h-11 rounded-lg border text-base font-medium" :class="tab === t.key ? 'border-outline-gray-5 bg-surface-gray-9 text-white' : 'border-outline-gray-2 bg-white'"
        @click="tab = t.key">{{ t.label }}</button>
    </div>
    <div class="flex flex-wrap gap-2">
      <button v-for="p in places" :key="p.warehouse" type="button" class="rounded-full border px-4 py-2 text-base"
        :class="place === p.warehouse ? 'border-outline-gray-5 bg-surface-gray-2 font-semibold' : 'border-outline-gray-2'" @click="pick(p.warehouse)">{{ p.name }}</button>
    </div>

    <template v-if="tab === 'count' && sheet">
      <p class="text-sm text-ink-gray-6">Type what's on the shelf. Leave a line blank if you didn't count it. Only differences are recorded.</p>
      <Section :title="sheet.place">
        <div v-for="r in sheet.rows" :key="r.item_code + (r.batch || '')" class="grid grid-cols-[1fr_auto] items-center gap-2 border-t border-outline-gray-1 py-2 first:border-0">
          <span class="text-base">{{ r.item_name }}
            <span class="block text-xs" :class="r.expired ? 'text-ink-red-7' : 'text-ink-gray-6'">{{ r.batch ? `${r.batch}, by ${fmt.date(r.best_before)}` : '' }} expected {{ fmt.qty(r.expected) }} {{ r.uom }}</span></span>
          <input v-model="r.counted" type="number" inputmode="decimal" min="0" step="any" :aria-label="`Counted ${r.item_name}`"
            class="h-11 w-24 rounded-lg border border-outline-gray-2 px-2 text-right text-lg" :placeholder="fmt.qty(r.expected)" />
        </div>
      </Section>
      <BigButton :busy="busy" @click="saveCount">Record the count</BigButton>
    </template>

    <template v-if="tab === 'throw' && sheet">
      <Section title="What's being thrown away?">
        <select v-model="toss.key" class="h-11 w-full rounded-lg border border-outline-gray-2 px-2 text-base">
          <option value="">Choose…</option>
          <option v-for="r in sheet.rows" :key="r.item_code + (r.batch || '')" :value="r.item_code + '|' + (r.batch || '')">
            {{ r.item_name }}{{ r.batch ? ` (${r.batch}${r.expired ? ', past best-before' : ''})` : '' }}: {{ fmt.qty(r.expected) }} {{ r.uom }}
          </option>
        </select>
        <label class="mt-3 block text-sm text-ink-gray-7">How much
          <input v-model.number="toss.qty" type="number" inputmode="decimal" min="0" step="any" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2" /></label>
        <label class="mt-3 block text-sm text-ink-gray-7">Why
          <select v-model="toss.reason" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2 text-base">
            <option>Past its best-before</option><option>Broken or damaged</option><option>Spilled</option><option>Damp or spoiled</option><option>Other</option>
          </select></label>
      </Section>
      <BigButton :busy="busy" :disabled="!toss.key || !(toss.qty > 0)" @click="saveToss">Throw it away</BigButton>
    </template>
  </div>
</template>
<script setup>
import { onMounted, reactive, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import BigButton from '@/components/BigButton.vue'
import Done from '@/components/Done.vue'
import { get, post } from '@/lib/api.js'
import * as fmt from '@/lib/format.js'

const tabs = [{ key: 'count', label: 'Count' }, { key: 'throw', label: 'Throw away' }]
const tab = ref('count'), places = ref([]), place = ref(''), sheet = ref(null)
const toss = reactive({ key: '', qty: null, reason: 'Past its best-before' })
const result = ref(null), error = ref(''), busy = ref(false)
async function pick(w) {
  place.value = w; error.value = ''
  try { sheet.value = await get('used.get_count_sheet', { warehouse: w }); sheet.value.rows.forEach((r) => (r.counted = '')) } catch (e) { error.value = e.message }
}
async function saveCount() {
  busy.value = true; error.value = ''
  try {
    result.value = await post('used.record_count', { warehouse: place.value,
      lines: sheet.value.rows.filter((r) => r.counted !== '' && r.counted !== null).map((r) => ({ item_code: r.item_code, batch: r.batch, counted: Number(r.counted) })) })
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
async function saveToss() {
  const [item_code, batch] = toss.key.split('|')
  busy.value = true; error.value = ''
  try { result.value = await post('used.throw_away', { item_code, batch: batch || null, qty: toss.qty, warehouse: place.value, reason: toss.reason }) }
  catch (e) { error.value = e.message } finally { busy.value = false }
}
function reset() { result.value = null; toss.key = ''; toss.qty = null; pick(place.value) }
onMounted(async () => {
  try { places.value = await get('used.get_places'); if (places.value.length) pick(places.value[0].warehouse) } catch (e) { error.value = e.message }
})
</script>
