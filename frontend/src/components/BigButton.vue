<template>
  <button :type="type" :disabled="disabled || busy"
    class="flex h-12 w-full items-center justify-center gap-2 rounded-xl px-4 text-base font-semibold disabled:opacity-50"
    :class="secondary ? 'border border-outline-gray-2 bg-white text-ink-gray-8 active:bg-surface-gray-2' : 'bg-surface-gray-9 text-white active:opacity-90'">
    <span v-if="busy" class="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" aria-hidden="true" />
    <slot />
  </button>
</template>
<script setup>
defineProps({ busy: Boolean, disabled: Boolean, secondary: Boolean, type: { type: String, default: 'button' } })
</script>
