<template>
  <Done v-if="result" :result="result" @again="reset" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <p v-if="owed === null" class="text-sm text-ink-gray-6">Loading…</p>
    <Section v-else-if="!owed.length" title="Nothing is owed">
      <p class="text-base text-ink-gray-7">No chocolatier has an open order. Order truffles first.</p>
    </Section>
    <template v-else-if="!order">
      <p class="text-base text-ink-gray-7">From whom?</p>
      <button v-for="o in owed" :key="o.name" type="button" class="w-full rounded-xl border border-outline-gray-1 bg-white p-4 text-left shadow-sm active:bg-surface-gray-2" @click="choose(o)">
        <div class="flex justify-between"><span class="text-base font-semibold">{{ o.chocolatier }}</span><span class="text-sm" :class="o.late ? 'text-ink-red-7' : 'text-ink-gray-6'">due {{ fmt.date(o.wanted_by) }}</span></div>
        <div class="mt-1 text-sm text-ink-gray-7">{{ fmt.qty(o.pending) }} {{ o.items.map((i) => i.item_name).join(', ') }} still owed</div>
      </button>
    </template>
    <form v-else class="space-y-4" @submit.prevent="save">
      <Section :title="`${order.chocolatier}: ${order.items[0].item_name}`">
        <p class="mb-3 text-sm text-ink-gray-6">{{ fmt.qty(order.pending) }} still owed. Count the good ones; best-before is set from the truffle's shelf life and goes on the labels.</p>
        <div class="flex items-center justify-between"><span class="text-base">Good truffles</span><Stepper v-model="qty" :min="1" label="truffles" /></div>
        <label class="mt-3 block text-sm text-ink-gray-7">Note (broken, missing, when the rest will come)
          <textarea v-model="note" rows="2" class="mt-1 w-full rounded-lg border border-outline-gray-2 p-2" /></label>
      </Section>
      <BigButton type="submit" :busy="busy" :disabled="!(qty > 0)">Record arrival</BigButton>
      <BigButton secondary @click="order = null">Different chocolatier</BigButton>
    </form>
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
import { ctx } from '@/lib/context.js'
import * as fmt from '@/lib/format.js'

const owed = ref(null), order = ref(null), qty = ref(0), note = ref(''), result = ref(null), error = ref(''), busy = ref(false)
async function load() { try { owed.value = await get('truffles.get_owed') } catch (e) { error.value = e.message; owed.value = [] } }
function choose(o) { order.value = o; qty.value = o.pending; ctx.desk = o.url }
async function save() {
  busy.value = true; error.value = ''
  try { result.value = await post('truffles.truffles_arrived', { subcontracting_order: order.value.name, qty: qty.value, note: note.value }) }
  catch (e) { error.value = e.message } finally { busy.value = false }
}
function reset() { result.value = null; order.value = null; note.value = ''; owed.value = null; load() }
onMounted(load)
</script>
