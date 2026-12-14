<template>
  <button
    type="button"
    :aria-label="label"
    :disabled="disabled"
    class="group flex h-12 w-12 shrink-0 cursor-pointer items-center justify-center rounded-full border-2 border-ink-80 bg-ink-90 text-white transition-colors hover:border-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:border-ink-80 md:h-16 md:w-16"
  >
    <ChevronLeft
      v-if="direction === 'prev'"
      aria-hidden="true"
      class="h-6 w-6 transition-transform group-enabled:group-hover:-translate-x-1 md:h-8 md:w-8"
    />
    <ChevronRight
      v-else
      aria-hidden="true"
      class="h-6 w-6 transition-transform group-enabled:group-hover:translate-x-1 md:h-8 md:w-8"
    />
  </button>
</template>

<script setup>
import { ChevronLeft, ChevronRight } from "lucide-vue-next";

// Round chevron button shared by the Features and Advantages carousels.
// Position and visibility are left to the caller (class).
defineProps({
  direction: { type: String, required: true, validator: (v) => ["prev", "next"].includes(v) },
  label: { type: String, required: true },
  disabled: { type: Boolean, default: false },
});
</script>
