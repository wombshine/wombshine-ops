<template>
  <div class="flex items-center gap-2">
    <button type="button" class="h-11 w-11 rounded-lg border border-outline-gray-2 bg-white text-xl font-medium text-ink-gray-8 active:bg-surface-gray-2 disabled:opacity-40"
      :disabled="modelValue <= min" :aria-label="`Fewer ${label}`" @click="set(modelValue - step)">−</button>
    <input type="number" inputmode="numeric" :min="min" :step="step" :aria-label="label"
      class="h-11 w-20 rounded-lg border border-outline-gray-2 text-center text-lg tabular-nums"
      :value="modelValue" @input="set($event.target.value)" />
    <button type="button" class="h-11 w-11 rounded-lg border border-outline-gray-2 bg-white text-xl font-medium text-ink-gray-8 active:bg-surface-gray-2"
      :aria-label="`More ${label}`" @click="set(modelValue + step)">+</button>
  </div>
</template>
<script setup>
const props = defineProps({ modelValue: { type: Number, default: 0 }, min: { type: Number, default: 0 }, step: { type: Number, default: 1 }, label: { type: String, default: '' } })
const emit = defineEmits(['update:modelValue'])
function set(v) {
  const n = Number(v)
  emit('update:modelValue', Number.isFinite(n) ? Math.max(props.min, n) : props.min)
}
</script>
