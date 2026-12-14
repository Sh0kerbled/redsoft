<template>
  <div class="adm-card p-5 flex flex-col gap-3 min-w-0">
    <div class="flex items-center justify-between gap-2">
      <span class="text-[13px] font-semibold uppercase tracking-wide text-[#9d9d9d] truncate">{{ label }}</span>
      <div class="w-9 h-9 rounded-[10px] flex items-center justify-center shrink-0" :class="accent ? 'bg-[#2a0b0b]' : 'bg-[#1f1e1e]'">
        <component :is="icon" class="w-[18px] h-[18px]" :class="accent ? 'text-[#ff6b6b]' : 'text-[#d9d9d9]'" />
      </div>
    </div>
    <div v-if="loading" class="adm-skeleton h-8 w-24"></div>
    <div v-else class="text-white text-[28px] font-bold leading-8 truncate">{{ value }}</div>
    <div v-if="hint && !loading" class="text-[13px] text-[#9d9d9d] truncate">{{ hint }}</div>
  </div>
</template>

<script setup>
defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], default: "" },
  hint: { type: String, default: "" },
  icon: { type: [Object, Function], required: true },
  accent: Boolean,
  loading: Boolean,
});
</script>
