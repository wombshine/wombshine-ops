<template>
  <div class="space-y-4">
    <Problem :message="error" />
    <p class="text-base text-ink-gray-7">Reprint labels for anything still in stock. Labels print on the DYMO LabelWriter (Large Address labels).</p>
    <input v-model="filter" type="search" placeholder="Find (e.g. cramp bark, box)" class="h-11 w-full rounded-lg border border-outline-gray-2 px-3" />
    <Section title="Batches in stock">
      <label v-for="b in shown" :key="b.batch + b.place" class="flex items-center gap-3 border-t border-outline-gray-1 py-2 first:border-0">
        <input v-model="picked" type="checkbox" :value="b.batch" class="h-5 w-5" />
        <span class="text-base">{{ b.item_name }}<span class="block text-xs text-ink-gray-6">{{ b.batch }}, by {{ fmt.date(b.best_before) }}, {{ fmt.qty(b.qty) }} in {{ b.place }}</span></span>
      </label>
      <p v-if="!shown.length" class="text-sm text-ink-gray-6">No batches found.</p>
    </Section>
    <div class="flex items-center gap-3"><span class="text-base">Copies of each</span><Stepper v-model="copies" :min="1" label="copies" /></div>
    <a :href="picked.length ? fmt.labelsUrl(picked.map((b) => ({ batch: b })), copies) : undefined" target="_blank" rel="noopener"
      class="flex h-12 items-center justify-center rounded-xl text-base font-semibold" :class="picked.length ? 'bg-surface-gray-9 text-white' : 'bg-surface-gray-3 text-ink-gray-5 pointer-events-none'">Print {{ picked.length }} label{{ picked.length === 1 ? '' : 's' }}</a>
  </div>
</template>
<script setup>
import { computed, onMounted, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import Stepper from '@/components/Stepper.vue'
import { get } from '@/lib/api.js'
import * as fmt from '@/lib/format.js'

const all = ref([]), filter = ref(''), picked = ref([]), copies = ref(1), error = ref('')
const shown = computed(() => {
  const f = filter.value.trim().toLowerCase()
  return all.value.filter((b) => !f || b.item_name.toLowerCase().includes(f) || b.batch.toLowerCase().includes(f))
})
onMounted(async () => { try { all.value = await get('labels.get_batches_in_stock') } catch (e) { error.value = e.message } })
</script>
