<template>
  <span
    class="inline-flex items-center gap-1 px-2.5 h-6 rounded-full text-[12px] font-semibold border whitespace-nowrap"
    :class="tone"
  >
    <slot>{{ label }}</slot>
  </span>
</template>

<script setup>
import { computed } from "vue";

// Known values get a fixed color; anything else is neutral.
const TONES = {
  pro: "bg-[#2a0b0b] text-[#ff8a8a] border-[#5b0002]",
  ultimate: "bg-[#1d1240] text-[#b7a6ff] border-[#3b2e86]",
  basic: "bg-[#1f1e1e] text-[#9d9d9d] border-[#434343]",
  active: "bg-emerald-950/60 text-emerald-400 border-emerald-900",
  cancelled: "bg-[#1f1e1e] text-[#9d9d9d] border-[#434343]",
  expired: "bg-amber-950/50 text-amber-400 border-amber-900",
  inactive: "bg-red-950/50 text-red-400 border-red-900",
  staff: "bg-sky-950/50 text-sky-400 border-sky-900",
  superuser: "bg-[#2a0b0b] text-[#ff8a8a] border-[#8b0000]",
  manual: "bg-violet-950/50 text-violet-300 border-violet-900",
  neutral: "bg-[#1f1e1e] text-[#d9d9d9] border-[#434343]",
};

const props = defineProps({
  value: { type: String, default: "neutral" },
  label: { type: String, default: "" },
});
const tone = computed(() => TONES[props.value] || TONES.neutral);
const label = computed(
  () => props.label || props.value.charAt(0).toUpperCase() + props.value.slice(1),
);
</script>
