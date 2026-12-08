<template>
  <Done v-if="result" :result="result" @again="result = null; sheet = null" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <Section title="Which powder, how much?">
      <div class="space-y-3">
        <div class="grid grid-cols-1 gap-2">
          <label v-for="m in mixes" :key="m.item_code" class="flex items-center gap-3 rounded-lg border border-outline-gray-2 p-3"
            :class="mix === m.item_code ? 'border-outline-gray-5 bg-surface-gray-2' : ''">
            <input v-model="mix" type="radio" name="mix" :value="m.item_code" class="h-5 w-5" />
            <span class="text-base">{{ m.item_name }}<span class="block text-sm text-ink-gray-6">{{ fmt.qty(m.in_stock) }} g in Stores</span></span>
          </label>
        </div>
        <label class="block text-sm text-ink-gray-7">Grams to mix
          <input v-model.number="grams" type="number" inputmode="decimal" min="1" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2 text-lg" /></label>
        <BigButton secondary :busy="loading" :disabled="!mix || !(grams > 0)" @click="loadSheet">Show weigh-out sheet</BigButton>
      </div>
    </Section>

    <Section v-if="sheet" :title="`Weigh out for ${fmt.qty(sheet.grams)} g`">
      <table class="w-full text-base">
        <thead><tr class="text-left text-sm text-ink-gray-6"><th class="pb-1">Powder</th><th class="pb-1 text-right">Grams</th></tr></thead>
        <tbody>
          <tr v-for="r in sheet.rows" :key="r.item_code" class="border-t border-outline-gray-1 align-top">
            <td class="py-2">{{ r.item_name }}<span v-if="r.use_batch" class="block text-xs text-ink-gray-6">use {{ r.use_batch }} (by {{ fmt.date(r.best_before) }})</span></td>
            <td class="py-2 text-right tabular-nums" :class="r.in_stock < r.grams ? 'text-ink-red-7 font-semibold' : ''">{{ r.grams.toFixed(2) }}</td>
          </tr>
        </tbody>
      </table>
      <div v-if="sheet.short.length" class="mt-3 rounded-lg bg-surface-red-1 p-3 text-base text-ink-red-7">
        Not enough: {{ sheet.short.map((s) => `${s.item_name} (short ${fmt.qty(s.short_by)} g)`).join(', ') }}.
      </div>
      <button type="button" class="no-print mt-3 text-sm text-ink-blue-7 underline" @click="print">Print this sheet</button>
    </Section>

    <form v-if="sheet && !sheet.short.length" class="no-print space-y-3" @submit.prevent="save">
      <label class="block text-sm text-ink-gray-7">Grams made (if a little was lost)
        <input v-model.number="made" type="number" inputmode="decimal" min="1" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2 text-lg" /></label>
      <BigButton type="submit" :busy="busy">We mixed it</BigButton>
    </form>
  </div>
</template>
<script setup>
import { onMounted, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import BigButton from '@/components/BigButton.vue'
import Done from '@/components/Done.vue'
import { get, post } from '@/lib/api.js'
import * as fmt from '@/lib/format.js'

const mixes = ref([]), mix = ref(''), grams = ref(500), made = ref(null), sheet = ref(null)
const result = ref(null), error = ref(''), busy = ref(false), loading = ref(false)
onMounted(async () => {
  try { mixes.value = await get('make.get_mixes'); if (mixes.value.length === 1) mix.value = mixes.value[0].item_code } catch (e) { error.value = e.message }
})
async function loadSheet() {
  loading.value = true; error.value = ''
  try { sheet.value = await get('make.get_mix_sheet', { item_code: mix.value, grams: grams.value }); made.value = grams.value } catch (e) { error.value = e.message } finally { loading.value = false }
}
function print() { window.print() }
async function save() {
  busy.value = true; error.value = ''
  try { result.value = await post('make.record_mix', { item_code: mix.value, grams: sheet.value.grams, grams_made: made.value }) } catch (e) { error.value = e.message } finally { busy.value = false }
}
</script>
