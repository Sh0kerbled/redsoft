<template>
  <button
    type="button"
    role="switch"
    :aria-checked="modelValue"
    :disabled="disabled"
    class="relative inline-flex h-6 w-11 shrink-0 items-center rounded-full border transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
    :class="modelValue ? 'bg-[#8b0000] border-[#a33839]' : 'bg-[#1f1e1e] border-[#434343]'"
    @click="$emit('update:modelValue', !modelValue)"
  >
    <span
      class="inline-block h-4 w-4 rounded-full bg-white shadow transition-transform"
      :class="modelValue ? 'translate-x-6' : 'translate-x-1'"
    />
  </button>
</template>

<script setup>
defineProps({ modelValue: Boolean, disabled: Boolean });
defineEmits(["update:modelValue"]);
</script>
