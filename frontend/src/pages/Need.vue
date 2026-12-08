<template>
  <div class="space-y-4">
    <Problem :message="error" />
    <Section title="What do we want to have ready?">
      <div v-for="p in products" :key="p.item_code" class="flex items-center justify-between gap-2 py-2">
        <span class="text-base">{{ p.item_name }}<span class="block text-xs text-ink-gray-6">{{ fmt.qty(p.in_stock) }} in stock</span></span>
        <Stepper v-model="p.want" :min="0" :step="p.item_code === 'WS-PT-CM-06' ? 5 : 1" :label="p.item_name" />
      </div>
      <div class="mt-3"><BigButton :busy="busy" :disabled="!products.some((p) => p.want > 0)" @click="ask">Work it out</BigButton></div>
    </Section>
    <Section v-if="answer" title="Here's what to do">
      <p v-if="!answer.steps.length" class="text-base">Nothing: we have enough.</p>
      <ol class="list-decimal space-y-3 pl-5 text-base">
        <li v-for="(s, i) in answer.steps" :key="i">
          <template v-if="s.kind === 'buy'">
            Buy:
            <ul class="mt-1 list-disc space-y-1 pl-5">
              <li v-for="b in s.items" :key="b.item_code">{{ fmt.qty(b.buy) }} {{ b.uom }} {{ b.item_name }}<span v-if="b.supplier" class="text-ink-gray-6"> from {{ b.supplier }}</span>
                <span class="block text-xs text-ink-gray-6">need {{ fmt.qty(b.need) }}, have {{ fmt.qty(b.have) }}</span></li>
            </ul>
            <a href="/desk/purchase-order/new" class="mt-1 inline-block text-sm text-ink-blue-7 underline">Raise orders in ERPNext ↗</a>
          </template>
          <template v-else-if="s.kind === 'order_truffles'">{{ s.text }} <router-link to="/order-truffles" class="text-sm text-ink-blue-7 underline">Order</router-link></template>
          <template v-else-if="s.kind === 'mix'">{{ s.text }} <router-link to="/mix" class="text-sm text-ink-blue-7 underline">Mix</router-link></template>
          <template v-else-if="s.kind === 'pack'">{{ s.text }} once the truffles are in</template>
          <template v-else>{{ s.text }}</template>
        </li>
      </ol>
      <p class="mt-3 text-xs text-ink-gray-6">A suggestion only: nothing has been ordered. Truffles are split evenly between the types.</p>
    </Section>
  </div>
</template>
<script setup>
import { onMounted, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import BigButton from '@/components/BigButton.vue'
import Stepper from '@/components/Stepper.vue'
import { get } from '@/lib/api.js'
import * as fmt from '@/lib/format.js'

const products = ref([]), answer = ref(null), error = ref(''), busy = ref(false)
onMounted(async () => { try { products.value = (await get('used.get_products')).map((p) => ({ ...p, want: 0 })) } catch (e) { error.value = e.message } })
async function ask() {
  busy.value = true; error.value = ''
  try { answer.value = await get('plan.what_do_we_need', { lines: products.value.filter((p) => p.want > 0).map((p) => ({ item_code: p.item_code, qty: p.want })) }) }
  catch (e) { error.value = e.message } finally { busy.value = false }
}
</script>
