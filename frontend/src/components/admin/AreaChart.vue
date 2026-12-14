<template>
  <div class="relative select-none" ref="wrap">
    <svg
      :viewBox="`0 0 ${W} ${H}`"
      class="w-full h-auto block"
      role="img"
      :aria-label="ariaLabel"
      @mousemove="onMove"
      @mouseleave="hover = null"
    >
      <defs>
        <linearGradient :id="gradientId" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" :stop-color="color" stop-opacity="0.45" />
          <stop offset="100%" :stop-color="color" stop-opacity="0" />
        </linearGradient>
      </defs>

      <!-- Horizontal grid + y labels -->
      <g v-for="tick in yTicks" :key="tick">
        <line :x1="PAD.l" :x2="W - PAD.r" :y1="y(tick)" :y2="y(tick)" stroke="#262626" stroke-dasharray="3 4" />
        <text :x="PAD.l - 8" :y="y(tick) + 4" text-anchor="end" fill="#7a7a7a" font-size="11">{{ tick }}</text>
      </g>

      <!-- X labels: about one per week -->
      <text
        v-for="i in xLabelIndexes"
        :key="`x${i}`"
        :x="x(i)"
        :y="H - 6"
        text-anchor="middle"
        fill="#7a7a7a"
        font-size="11"
      >
        {{ shortDate(points[i].date) }}
      </text>

      <template v-if="points.length">
        <path :d="areaPath" :fill="`url(#${gradientId})`" />
        <path :d="linePath" fill="none" :stroke="color" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" />
      </template>

      <g v-if="hover !== null">
        <line :x1="x(hover)" :x2="x(hover)" :y1="PAD.t" :y2="H - PAD.b" stroke="#434343" />
        <circle :cx="x(hover)" :cy="y(points[hover].count)" r="5" :fill="color" stroke="#000" stroke-width="2" />
      </g>
    </svg>

    <div
      v-if="hover !== null"
      class="absolute pointer-events-none -translate-x-1/2 -translate-y-full px-3 py-2 rounded-[10px] bg-[#1f1e1e] border border-[#434343] text-[12px] shadow-lg whitespace-nowrap"
      :style="tooltipStyle"
    >
      <div class="text-[#9d9d9d]">{{ longDate(points[hover].date) }}</div>
      <div class="text-white font-semibold">{{ points[hover].count }} {{ unit }}</div>
    </div>

    <div v-if="!points.length" class="absolute inset-0 flex items-center justify-center text-[#7a7a7a] text-[14px]">
      No data for this period
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";

const props = defineProps({
  points: { type: Array, default: () => [] }, // [{date: "YYYY-MM-DD", count}]
  color: { type: String, default: "#e11d48" },
  unit: { type: String, default: "" },
  ariaLabel: { type: String, default: "Chart" },
});

const W = 640;
const H = 220;
const PAD = { t: 16, r: 12, b: 26, l: 36 };
const gradientId = `grad-${Math.random().toString(36).slice(2, 9)}`;
const wrap = ref(null);
const hover = ref(null);

// Four equal whole-number gridline steps, with the step rounded up to 1/2/5 x 10^n.
const tickStep = computed(() => {
  const m = Math.max(0, ...props.points.map((p) => p.count));
  const raw = Math.max(1, m / 4);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const n = raw / mag;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * mag;
});
const max = computed(() => tickStep.value * 4);
const yTicks = computed(() => [0, 1, 2, 3, 4].map((i) => tickStep.value * i));

const x = (i) => {
  const n = props.points.length;
  return n <= 1 ? (PAD.l + W - PAD.r) / 2 : PAD.l + (i / (n - 1)) * (W - PAD.l - PAD.r);
};
const y = (v) => PAD.t + (1 - v / max.value) * (H - PAD.t - PAD.b);

const linePath = computed(() =>
  props.points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.count).toFixed(1)}`).join(" "),
);
const areaPath = computed(() => {
  const n = props.points.length;
  if (!n) return "";
  const base = H - PAD.b;
  return `${linePath.value} L${x(n - 1).toFixed(1)},${base} L${x(0).toFixed(1)},${base} Z`;
});

const xLabelIndexes = computed(() => {
  const n = props.points.length;
  if (!n) return [];
  const step = Math.max(1, Math.round(n / 5));
  const idx = [];
  for (let i = 0; i < n; i += step) idx.push(i);
  if (idx[idx.length - 1] !== n - 1 && n - 1 - idx[idx.length - 1] > step / 2) idx.push(n - 1);
  return idx;
});

function onMove(e) {
  const n = props.points.length;
  if (!n) return;
  const rect = e.currentTarget.getBoundingClientRect();
  const sx = ((e.clientX - rect.left) / rect.width) * W;
  const ratio = (sx - PAD.l) / (W - PAD.l - PAD.r);
  hover.value = Math.min(n - 1, Math.max(0, Math.round(ratio * (n - 1))));
}

const tooltipStyle = computed(() => {
  if (hover.value === null) return {};
  const i = hover.value;
  return {
    left: `${(x(i) / W) * 100}%`,
    top: `calc(${(y(props.points[i].count) / H) * 100}% - 10px)`,
  };
});

const parse = (d) => new Date(`${d}T00:00:00`);
const shortDate = (d) => parse(d).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
const longDate = (d) =>
  parse(d).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
</script>
