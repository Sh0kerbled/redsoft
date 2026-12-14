<template>
  <div class="flex flex-wrap items-start justify-between gap-4 mb-6">
    <div class="min-w-0">
      <h1 class="text-white text-[28px] font-bold leading-9 truncate">{{ title }}</h1>
      <p v-if="subtitle" class="text-[#9d9d9d] text-[14px] mt-1">{{ subtitle }}</p>
    </div>
    <div class="flex flex-wrap items-center gap-3"><slot /></div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: "" },
});
</script>
