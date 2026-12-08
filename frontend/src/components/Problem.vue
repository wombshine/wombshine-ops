<template>
  <div v-if="message" role="alert" class="whitespace-pre-line rounded-lg border border-outline-red-2 bg-surface-red-1 p-3 text-base text-ink-red-7">{{ message }}</div>
</template>
<script setup>
defineProps({ message: String })
</script>
