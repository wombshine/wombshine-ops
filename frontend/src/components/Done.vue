<template>
  <div class="space-y-4" data-testid="done">
    <div class="rounded-xl border border-outline-green-2 bg-surface-green-1 p-4">
      <p class="text-lg font-semibold text-ink-green-7">Done</p>
      <p class="mt-1 text-base text-ink-gray-8">{{ result.message }}</p>
    </div>
    <Section v-if="result.labels && result.labels.length" title="Labels">
      <p class="mb-3 text-sm text-ink-gray-6">
        {{ result.labels.length === 1 ? 'One batch' : result.labels.length + ' batches' }}, best before
        {{ [...new Set(result.labels.map((l) => fmt.date(l.best_before)))].join(', ') }}.
      </p>
      <div class="mb-3 flex items-center gap-3">
        <span class="text-sm text-ink-gray-7">Copies of each</span>
        <Stepper v-model="copies" :min="1" label="copies" />
      </div>
      <a :href="fmt.labelsUrl(result.labels, copies)" target="_blank" rel="noopener"
        class="flex h-12 items-center justify-center rounded-xl bg-surface-gray-9 text-base font-semibold text-white">Print labels</a>
    </Section>
    <Section title="In ERPNext">
      <ul class="space-y-2">
        <li v-for="d in result.documents" :key="d.name">
          <a :href="d.url" target="_blank" rel="noopener" class="text-base text-ink-blue-7 underline">{{ d.doctype }} {{ d.name }} ↗</a>
        </li>
        <li v-if="!result.documents.length" class="text-sm text-ink-gray-6">Nothing needed recording.</li>
      </ul>
    </Section>
    <Problem :message="error" />
    <div class="grid grid-cols-2 gap-3">
      <BigButton secondary @click="$emit('again')">Record another</BigButton>
      <BigButton secondary @click="$router.push('/')">Home</BigButton>
    </div>
    <button v-if="result.job && !undone" type="button" class="w-full py-2 text-sm text-ink-gray-6 underline" :disabled="busy" @click="undo">
      Undo this (cancels what was just recorded)
    </button>
    <p v-if="undone" class="text-center text-sm text-ink-gray-7">Undone. Nothing from this job is left in ERPNext.</p>
  </div>
</template>
<script setup>
import { ref } from 'vue'
import Section from './Section.vue'
import Stepper from './Stepper.vue'
import BigButton from './BigButton.vue'
import Problem from './Problem.vue'
import * as fmt from '@/lib/format.js'
import { post } from '@/lib/api.js'
const props = defineProps({ result: { type: Object, required: true } })
defineEmits(['again'])
const copies = ref(1)
const undone = ref(false)
const busy = ref(false)
const error = ref('')
async function undo() {
  if (!confirm('Undo this? Everything it recorded will be cancelled.')) return
  busy.value = true
  error.value = ''
  try {
    await post('recent.undo', { job: props.result.job })
    undone.value = true
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
</script>
