<template>
  <div class="flex flex-col items-center justify-center gap-3 py-16 text-center">
    <div class="w-14 h-14 rounded-full bg-[#1f1e1e] border border-[#2c2c2c] flex items-center justify-center">
      <component :is="icon" class="w-6 h-6 text-[#7a7a7a]" />
    </div>
    <p class="text-white font-semibold text-[16px]">{{ title }}</p>
    <p v-if="message" class="text-[#9d9d9d] text-[14px] max-w-[360px]">{{ message }}</p>
    <slot />
  </div>
</template>

<script setup>
import { Inbox } from "lucide-vue-next";

defineProps({
  title: { type: String, default: "Nothing here yet" },
  message: { type: String, default: "" },
  icon: { type: [Object, Function], default: () => Inbox },
});
</script>
