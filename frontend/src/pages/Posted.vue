<template>
  <Done v-if="result" :result="result" @again="reset" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <Section title="What went in the post?">
      <div v-for="p in products" :key="p.item_code" class="flex items-center justify-between gap-2 border-t border-outline-gray-1 py-3 first:border-0 first:pt-0">
        <span class="text-base">{{ p.item_name }}<span class="block text-xs text-ink-gray-6">{{ fmt.qty(p.in_stock) }} in stock</span></span>
        <Stepper v-model="p.qty" :min="0" :label="p.item_name" @update:model-value="syncParcels" />
      </div>
    </Section>
    <Section title="Parcels">
      <div class="flex items-center justify-between"><span class="text-base">Postal boxes used</span><Stepper v-model="parcels" :min="0" label="parcels" @update:model-value="parcelsTouched = true" /></div>
      <label class="mt-3 block text-sm text-ink-gray-7">Shopify order numbers (optional)
        <input v-model="reference" type="text" placeholder="#1041 #1042" class="mt-1 h-11 w-full rounded-lg border border-outline-gray-2 px-2" /></label>
    </Section>
    <BigButton :busy="busy" :disabled="!products.some((p) => p.qty > 0)" @click="save">Record what was posted</BigButton>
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

const BOX = 'WS-PT-CM-06'
const products = ref([]), parcels = ref(0), parcelsTouched = ref(false), reference = ref('')
const result = ref(null), error = ref(''), busy = ref(false)
function syncParcels() {
  if (!parcelsTouched.value) parcels.value = (products.value.find((p) => p.item_code === BOX) || { qty: 0 }).qty
}
async function load() { try { products.value = (await get('used.get_products')).map((p) => ({ ...p, qty: 0 })) } catch (e) { error.value = e.message } }
async function save() {
  busy.value = true; error.value = ''
  try {
    result.value = await post('used.after_posting', {
      lines: products.value.filter((p) => p.qty > 0).map((p) => ({ item_code: p.item_code, qty: p.qty })),
      parcels: parcels.value, reference: reference.value,
    })
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
function reset() { result.value = null; parcels.value = 0; parcelsTouched.value = false; reference.value = ''; load() }
onMounted(load)
</script>
