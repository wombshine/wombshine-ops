<template>
  <Done v-if="result" :result="result" @again="result = null; plan = null" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <Section title="Which truffle, how many, by when?">
      <div class="space-y-3">
        <label v-for="t in options" :key="t.item_code" class="flex items-center gap-3 rounded-lg border border-outline-gray-2 p-3"
          :class="truffle === t.item_code ? 'border-outline-gray-5 bg-surface-gray-2' : ''">
          <input v-model="truffle" type="radio" name="truffle" :value="t.item_code" class="h-5 w-5" @change="plan = null" />
          <span class="text-base">{{ t.item_name }}<span class="block text-sm text-ink-gray-6">from {{ t.chocolatier }}; {{ fmt.qty(t.in_stock) }} in stock</span></span>
        </label>
        <div class="flex items-center justify-between"><span class="text-base">How many truffles</span><Stepper v-model="qty" :min="1" :step="10" label="truffles" @update:model-value="plan = null" /></div>
        <label class="block text-sm text-ink-gray-7">Wanted by
          <input v-model="wantedBy" type="date" :min="fmt.today()" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2" /></label>
        <BigButton secondary :busy="loading" :disabled="!truffle || !(qty > 0)" @click="loadPlan">Work out the powder</BigButton>
      </div>
    </Section>

    <Section v-if="plan" title="Powder to post">
      <div v-for="m in plan.materials" :key="m.item_code" class="space-y-1 text-base">
        <p>{{ fmt.qty(plan.qty) }} truffles need <b>{{ fmt.qty(m.needed) }} g</b> of {{ m.item_name }}.</p>
        <p class="text-ink-gray-7">{{ plan.chocolatier }} holds {{ fmt.qty(m.at_chocolatier) }} g<span v-if="m.promised">, {{ fmt.qty(m.promised) }} g of it for orders already placed</span>.</p>
        <p class="text-lg font-semibold">{{ m.to_send > 0 ? `Post ${fmt.qty(m.to_send)} g` : 'No powder to post' }}</p>
        <p v-if="m.to_send > m.in_stores" class="font-semibold text-ink-red-7">Only {{ fmt.qty(m.in_stores) }} g in Stores: mix some first.</p>
      </div>
      <label class="mt-3 flex items-center gap-3 text-base"><input v-model="sendPowder" type="checkbox" class="h-5 w-5" /> I'm posting the powder now</label>
      <div class="mt-4"><BigButton :busy="busy" @click="save">Place the order</BigButton></div>
    </Section>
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

const options = ref([]), truffle = ref(''), qty = ref(100), wantedBy = ref(fmt.today(14)), plan = ref(null), sendPowder = ref(true)
const result = ref(null), error = ref(''), busy = ref(false), loading = ref(false)
onMounted(async () => { try { options.value = await get('truffles.get_truffle_options') } catch (e) { error.value = e.message } })
async function loadPlan() {
  loading.value = true; error.value = ''
  try { plan.value = await get('truffles.get_truffle_plan', { truffle: truffle.value, qty: qty.value }) } catch (e) { error.value = e.message } finally { loading.value = false }
}
async function save() {
  busy.value = true; error.value = ''
  try { result.value = await post('truffles.order_truffles', { truffle: truffle.value, qty: qty.value, wanted_by: wantedBy.value, send_powder: sendPowder.value ? 1 : 0 }) }
  catch (e) { error.value = e.message } finally { busy.value = false }
}
</script>
