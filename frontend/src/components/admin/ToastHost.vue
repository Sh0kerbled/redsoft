<template>
  <div
    class="fixed bottom-4 right-4 sm:bottom-6 sm:right-6 z-[100] flex flex-col gap-3 w-[360px] max-w-[calc(100vw-2rem)] pointer-events-none"
    aria-live="polite"
  >
    <transition-group
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0 translate-y-2"
      leave-active-class="transition duration-150 ease-in"
      leave-to-class="opacity-0 translate-x-4"
    >
      <div
        v-for="t in toasts"
        :key="t.id"
        class="pointer-events-auto flex items-start gap-3 p-4 rounded-[14px] border shadow-xl bg-[#161616]"
        :class="styles[t.type].border"
        role="status"
      >
        <component :is="styles[t.type].icon" class="w-5 h-5 shrink-0" :class="styles[t.type].text" />
        <p class="flex-1 text-[14px] leading-5 text-[#e5e5e5] break-words">{{ t.message }}</p>
        <button class="text-[#7a7a7a] hover:text-white" aria-label="Dismiss" @click="dismissToast(t.id)">
          <X class="w-4 h-4" />
        </button>
      </div>
    </transition-group>
  </div>
</template>

<script setup>
import { CheckCircle2, AlertTriangle, Info, X } from "lucide-vue-next";
import { toasts, dismissToast } from "./toast";

const styles = {
  success: { icon: CheckCircle2, text: "text-emerald-400", border: "border-emerald-900/60" },
  error: { icon: AlertTriangle, text: "text-red-400", border: "border-red-900/70" },
  info: { icon: Info, text: "text-sky-400", border: "border-sky-900/60" },
};
</script>
