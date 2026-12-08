<template>
  <div class="space-y-3">
    <Problem :message="error" />
    <p v-if="jobs === null" class="text-sm text-ink-gray-6">Loading…</p>
    <p v-else-if="!jobs.length" class="text-base text-ink-gray-7">Nothing recorded yet.</p>
    <Section v-for="j in jobs || []" :key="j.name" :title="j.job_type">
      <p class="text-base" :class="j.status === 'Undone' ? 'text-ink-gray-5 line-through' : ''">{{ j.summary }}</p>
      <p class="mt-1 text-xs text-ink-gray-6">{{ new Date(j.creation.replace(' ', 'T')).toLocaleString('en-GB') }}<span v-if="j.status === 'Undone'"> · undone</span></p>
      <div class="mt-2 flex flex-wrap gap-x-4 gap-y-1">
        <a v-for="d in j.documents" :key="d.name" :href="d.url" target="_blank" rel="noopener" class="text-sm text-ink-blue-7 underline">{{ d.doctype }} {{ d.name }} ↗</a>
      </div>
      <button v-if="j.can_undo" type="button" class="mt-3 h-10 rounded-lg border border-outline-gray-2 px-4 text-sm font-medium active:bg-surface-gray-2" :disabled="busy === j.name" @click="undo(j)">Undo</button>
    </Section>
  </div>
</template>
<script setup>
import { onMounted, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import { get, post } from '@/lib/api.js'

const jobs = ref(null), error = ref(''), busy = ref('')
async function load() { try { jobs.value = await get('recent.get_recent') } catch (e) { error.value = e.message; jobs.value = [] } }
async function undo(j) {
  if (!confirm(`Undo "${j.summary}"? Everything it recorded will be cancelled.`)) return
  busy.value = j.name; error.value = ''
  try { await post('recent.undo', { job: j.name }); await load() } catch (e) { error.value = e.message } finally { busy.value = '' }
}
onMounted(load)
</script>
