<template>
  <th :aria-sort="ariaSort">
    <button class="inline-flex items-center gap-1 uppercase hover:text-white transition-colors" @click="$emit('sort', field)">
      {{ label }}
      <ArrowUp v-if="ordering === field" class="w-3.5 h-3.5 text-white" />
      <ArrowDown v-else-if="ordering === `-${field}`" class="w-3.5 h-3.5 text-white" />
      <ArrowUpDown v-else class="w-3.5 h-3.5 opacity-40" />
    </button>
  </th>
</template>

<script setup>
import { computed } from "vue";
import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-vue-next";

const props = defineProps({
  label: { type: String, required: true },
  field: { type: String, required: true },
  ordering: { type: String, default: "" },
});
defineEmits(["sort"]);

const ariaSort = computed(() =>
  props.ordering === props.field
    ? "ascending"
    : props.ordering === `-${props.field}`
      ? "descending"
      : "none",
);
</script>
