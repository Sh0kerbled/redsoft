<template>
  <div class="flex flex-col items-center justify-center gap-3 py-16 text-center">
    <div
      class="w-14 h-14 rounded-full flex items-center justify-center border"
      :class="forbidden ? 'bg-[#2a0b0b] border-[#5b0002]' : 'bg-[#1f1e1e] border-[#2c2c2c]'"
    >
      <ShieldX v-if="forbidden" class="w-6 h-6 text-red-400" />
      <AlertTriangle v-else class="w-6 h-6 text-amber-400" />
    </div>
    <p class="text-white font-semibold text-[16px]">
      {{ forbidden ? "Access denied" : "Something went wrong" }}
    </p>
    <p class="text-[#9d9d9d] text-[14px] max-w-[380px]">
      {{ forbidden ? "Your account doesn't have permission to view this section." : message }}
    </p>
    <button v-if="!forbidden" class="adm-btn adm-btn-ghost adm-btn-sm mt-1" @click="$emit('retry')">
      <RotateCw class="w-4 h-4" /> Try again
    </button>
  </div>
</template>

<script setup>
import { AlertTriangle, RotateCw, ShieldX } from "lucide-vue-next";

defineProps({
  message: { type: String, default: "" },
  forbidden: Boolean,
});
defineEmits(["retry"]);
</script>
