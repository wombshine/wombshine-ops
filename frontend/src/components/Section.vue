<template>
  <section class="rounded-xl border border-outline-gray-1 bg-white p-4 shadow-sm">
    <h2 v-if="title" class="mb-3 text-base font-semibold text-ink-gray-9">{{ title }}</h2>
    <slot />
  </section>
</template>
<script setup>
defineProps({ title: String })
</script>
