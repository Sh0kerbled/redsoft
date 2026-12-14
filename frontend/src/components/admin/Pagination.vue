<template>
  <div class="flex flex-wrap items-center justify-between gap-4 px-4 py-3 text-[13px] text-[#9d9d9d]">
    <div class="flex items-center gap-2">
      <span>Rows per page</span>
      <select
        class="adm-input adm-input-sm"
        :value="size"
        @change="$emit('update:size', Number($event.target.value))"
      >
        <option v-for="n in [10, 25, 50, 100]" :key="n" :value="n">{{ n }}</option>
      </select>
    </div>
    <span>{{ rangeLabel }}</span>
    <div class="flex items-center gap-1">
      <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="page <= 1" aria-label="First page" @click="go(1)">
        <ChevronsLeft class="w-4 h-4" />
      </button>
      <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="page <= 1" aria-label="Previous page" @click="go(page - 1)">
        <ChevronLeft class="w-4 h-4" />
      </button>
      <span class="px-3 text-white">{{ page }} / {{ pages }}</span>
      <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="page >= pages" aria-label="Next page" @click="go(page + 1)">
        <ChevronRight class="w-4 h-4" />
      </button>
      <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="page >= pages" aria-label="Last page" @click="go(pages)">
        <ChevronsRight class="w-4 h-4" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from "lucide-vue-next";

const props = defineProps({
  page: { type: Number, required: true },
  size: { type: Number, required: true },
  count: { type: Number, required: true },
});
const emit = defineEmits(["update:page", "update:size"]);

const pages = computed(() => Math.max(1, Math.ceil(props.count / props.size)));
const rangeLabel = computed(() => {
  if (!props.count) return "0 results";
  const start = (props.page - 1) * props.size + 1;
  const end = Math.min(props.page * props.size, props.count);
  return `${start}–${end} of ${props.count}`;
});
const go = (p) => emit("update:page", Math.min(Math.max(1, p), pages.value));
</script>
