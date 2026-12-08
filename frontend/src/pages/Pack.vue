<template>
  <Done v-if="result" :result="result" @again="reset" />
  <div v-else class="space-y-4">
    <Problem :message="error" />
    <p class="text-base text-ink-gray-7">Six truffles a box, one to three types, one Truffle Card per type.</p>
    <Section v-for="(g, i) in groups" :key="i" :title="groups.length > 1 ? `Boxes, mix ${i + 1}` : 'Boxes'">
      <div class="flex items-center justify-between"><span class="text-base">How many boxes</span><Stepper v-model="g.boxes" :min="1" label="boxes" /></div>
      <p class="mt-3 text-sm text-ink-gray-6">In each box:</p>
      <div class="mt-1 flex flex-wrap gap-2">
        <button v-for="p in quick" :key="p.label" type="button" class="rounded-full border border-outline-gray-2 px-3 py-2 text-sm active:bg-surface-gray-2" @click="g.truffles = { ...p.truffles }">{{ p.label }}</button>
      </div>
      <div v-for="t in options.truffles" :key="t.item_code" class="mt-3 flex items-center justify-between gap-2">
        <span class="text-base">{{ t.item_name }}<span class="block text-xs text-ink-gray-6">{{ fmt.qty(t.in_stock) }} in stock</span></span>
        <Stepper v-model="g.truffles[t.item_code]" :min="0" :label="t.item_name" />
      </div>
      <p class="mt-3 text-sm" :class="check(g).ok ? 'text-ink-green-7' : 'text-ink-red-7'">{{ check(g).ok ? `Six truffles, ${check(g).types} card${check(g).types > 1 ? 's' : ''} a box.` : check(g).error }}</p>
      <button v-if="groups.length > 1" type="button" class="mt-2 text-sm text-ink-gray-6 underline" @click="groups.splice(i, 1)">Remove this mix</button>
    </Section>
    <BigButton secondary @click="addGroup">Some boxes had a different mix</BigButton>

    <Section title="Pick list">
      <ul class="space-y-1 text-base">
        <li v-for="(n, code) in sum.truffles" :key="code" class="flex justify-between"><span>{{ nameOf(code) }}</span><span class="tabular-nums">{{ n }}</span></li>
        <li v-for="(n, code) in sum.cards" :key="code" class="flex justify-between"><span>Truffle Card: {{ nameOf(cardTruffle(code)).replace(/ Truffle$/, '') }}</span><span class="tabular-nums">{{ n }}</span></li>
        <li class="flex justify-between text-ink-gray-7"><span>Box kit (lid, base, insert, sticker, 6 holders, 2 tea bags)</span><span class="tabular-nums">× {{ sum.boxes }}</span></li>
      </ul>
    </Section>
    <BigButton :busy="busy" :disabled="!allOk" @click="save">We packed {{ sum.boxes }} box{{ sum.boxes === 1 ? '' : 'es' }}</BigButton>
  </div>
</template>
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import BigButton from '@/components/BigButton.vue'
import Stepper from '@/components/Stepper.vue'
import Done from '@/components/Done.vue'
import { get, post } from '@/lib/api.js'
import { checkBox, presets, totals } from '@/lib/box.js'
import * as fmt from '@/lib/format.js'

const options = ref({ truffles: [] }), result = ref(null), error = ref(''), busy = ref(false)
const groups = reactive([])
const blank = () => ({ boxes: 1, truffles: Object.fromEntries(options.value.truffles.map((t) => [t.item_code, 0])) })
const quick = computed(() => presets(options.value.truffles))
const check = (g) => checkBox(g.truffles)
const allOk = computed(() => groups.length && groups.every((g) => g.boxes > 0 && check(g).ok))
const sum = computed(() => totals(groups, options.value.truffles))
const nameOf = (code) => (options.value.truffles.find((t) => t.item_code === code) || { item_name: code }).item_name
const cardTruffle = (card) => (options.value.truffles.find((t) => t.card === card) || {}).item_code
function addGroup() { groups.push(blank()) }
async function load() {
  try {
    options.value = await get('pack.get_packing_options')
    groups.splice(0, groups.length, blank())
    if (quick.value.length > options.value.truffles.length) groups[0].truffles = { ...groups[0].truffles, ...quick.value[options.value.truffles.length].truffles }
  } catch (e) { error.value = e.message }
}
async function save() {
  busy.value = true; error.value = ''
  try {
    result.value = await post('pack.pack_boxes', {
      groups: groups.map((g) => ({ boxes: g.boxes, truffles: Object.fromEntries(Object.entries(g.truffles).filter(([, n]) => n > 0)) })),
    })
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
function reset() { result.value = null; load() }
onMounted(load)
</script>
