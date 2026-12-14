<template>
  <div class="min-w-0">
    <label v-if="label" class="adm-label" :for="forId">{{ label }}</label>
    <slot />
    <p v-if="error" class="mt-1.5 text-[13px] text-red-400" role="alert">{{ error }}</p>
    <p v-else-if="hint" class="mt-1.5 text-[12px] text-[#7a7a7a]">{{ hint }}</p>
  </div>
</template>

<script setup>
defineProps({
  label: { type: String, default: "" },
  error: { type: String, default: "" },
  hint: { type: String, default: "" },
  forId: { type: String, default: undefined },
});
</script>
