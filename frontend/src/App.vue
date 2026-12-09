<template>
  <div class="mx-auto min-h-screen max-w-xl pb-16">
    <header class="no-print sticky top-0 z-10 flex items-center gap-2 border-b border-outline-gray-1 bg-white/95 px-3 py-2 backdrop-blur">
      <button v-if="route.name !== 'home'" type="button" class="flex h-10 w-10 items-center justify-center rounded-lg text-2xl text-ink-gray-7 active:bg-surface-gray-2"
        aria-label="Back to home" @click="router.push('/')">‹</button>
      <h1 class="min-w-0 flex-1 truncate text-lg font-semibold text-ink-gray-9">{{ route.meta.title || 'Wombshine operations' }}</h1>
      <a :href="ctx.desk || boot.links.desk" class="rounded-lg border border-outline-gray-2 px-3 py-2 text-sm font-medium text-ink-gray-8 active:bg-surface-gray-2"
        data-testid="to-erpnext">ERPNext ↗</a>
      <a :href="helpUrl(route.name)" target="_blank" rel="noopener" class="rounded-lg px-2 py-2 text-sm text-ink-gray-7 underline">Help</a>
    </header>
    <main class="space-y-4 px-3 pt-4">
      <router-view :key="route.fullPath" />
    </main>
  </div>
</template>
<script setup>
import { watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { boot } from '@/lib/api.js'
import { ctx } from '@/lib/context.js'
import { helpUrl } from '@/lib/help.js'
const route = useRoute()
const router = useRouter()
watch(() => route.fullPath, () => { ctx.desk = null })
</script>
