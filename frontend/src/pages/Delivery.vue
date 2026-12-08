<template>
  <Done v-if="result" :result="result" @again="reset" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <p v-if="orders === null" class="text-sm text-ink-gray-6">Loading orders…</p>
    <Section v-else-if="!orders.length" title="No open orders">
      <p class="text-base text-ink-gray-7">Nothing is on order, so there's nothing to tick off. If something arrived without an order, record it in ERPNext.</p>
      <a href="/desk/purchase-receipt/new" class="mt-3 inline-block text-base text-ink-blue-7 underline">New Purchase Receipt in ERPNext ↗</a>
    </Section>

    <template v-else-if="!order">
      <p class="text-base text-ink-gray-7">Which order is it?</p>
      <button v-for="o in orders" :key="o.name" type="button" class="w-full rounded-xl border border-outline-gray-1 bg-white p-4 text-left shadow-sm active:bg-surface-gray-2"
        @click="choose(o)">
        <div class="flex justify-between"><span class="text-base font-semibold">{{ o.supplier }}</span><span class="text-sm text-ink-gray-6">due {{ fmt.date(o.schedule_date) }}</span></div>
        <div class="mt-1 text-sm text-ink-gray-7">{{ o.lines.map((l) => l.item_name).join(', ') }}</div>
      </button>
    </template>

    <form v-else class="space-y-4" @submit.prevent="save">
      <Section :title="order.supplier">
        <p class="mb-3 text-sm text-ink-gray-6">Tick what came. The best-before is filled in from the item's shelf life, because packs don't carry one: change it if the paperwork says otherwise.</p>
        <div v-for="l in lines" :key="l.po_detail" class="border-t border-outline-gray-1 py-3 first:border-0 first:pt-0">
          <label class="flex items-start gap-3">
            <input v-model="l.came" type="checkbox" class="mt-1 h-6 w-6" />
            <span class="text-base font-medium">{{ l.item_name }}<span class="block text-sm font-normal text-ink-gray-6">{{ fmt.qty(l.pending) }} {{ l.uom }} on order</span></span>
          </label>
          <div v-if="l.came" class="mt-2 grid grid-cols-2 gap-3 pl-9">
            <label class="text-sm text-ink-gray-7">How much ({{ l.uom }})
              <input v-model.number="l.qty" type="number" inputmode="decimal" min="0" step="any" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2" /></label>
            <label v-if="l.batch_tracked" class="text-sm text-ink-gray-7">Best before
              <input v-model="l.best_before" type="date" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2" /></label>
          </div>
        </div>
      </Section>
      <BigButton type="submit" :busy="busy" :disabled="!lines.some((l) => l.came && l.qty > 0)">Record delivery</BigButton>
      <BigButton secondary @click="order = null">Different order</BigButton>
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
import { ctx } from '@/lib/context.js'
import * as fmt from '@/lib/format.js'

const orders = ref(null), order = ref(null), lines = ref([]), result = ref(null), error = ref(''), busy = ref(false)
async function load() {
  try { orders.value = await get('receive.get_open_orders') } catch (e) { error.value = e.message; orders.value = [] }
}
function choose(o) {
  order.value = o
  ctx.desk = o.url
  lines.value = o.lines.map((l) => ({ ...l, came: o.lines.length === 1, qty: l.pending }))
}
async function save() {
  busy.value = true; error.value = ''
  try {
    result.value = await post('receive.receive_delivery', {
      purchase_order: order.value.name,
      lines: lines.value.filter((l) => l.came && l.qty > 0).map((l) => ({ po_detail: l.po_detail, qty: l.qty, best_before: l.best_before })),
    })
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
function reset() { result.value = null; order.value = null; orders.value = null; load() }
onMounted(load)
</script>
