<template>
  <teleport to="body">
    <transition
      enter-active-class="transition duration-150 ease-out"
      enter-from-class="opacity-0"
      leave-active-class="transition duration-100 ease-in"
      leave-to-class="opacity-0"
    >
      <div
        v-if="open"
        class="fixed inset-0 z-[90] flex items-center justify-center bg-black/70 backdrop-blur-[2px] p-4"
        @mousedown.self="$emit('close')"
      >
        <div
          class="adm-card w-full p-6 shadow-2xl max-h-[90vh] overflow-y-auto"
          :style="{ maxWidth: width }"
          role="dialog"
          aria-modal="true"
        >
          <div class="flex items-start justify-between gap-4 mb-5">
            <h3 class="text-white text-[20px] font-bold">{{ title }}</h3>
            <button class="text-[#7a7a7a] hover:text-white" aria-label="Close" @click="$emit('close')">
              <X class="w-5 h-5" />
            </button>
          </div>
          <slot />
          <div v-if="$slots.footer" class="flex justify-end gap-3 mt-6">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </transition>
  </teleport>
</template>

<script setup>
import { X } from "lucide-vue-next";
import { useEventListener } from "@vueuse/core";

const props = defineProps({
  open: Boolean,
  title: { type: String, default: "" },
  width: { type: String, default: "480px" },
});
const emit = defineEmits(["close"]);

useEventListener(document, "keydown", (e) => {
  if (props.open && e.key === "Escape") emit("close");
});
</script>
