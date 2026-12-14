<template>
  <tr v-for="r in rows" :key="r">
    <td v-for="c in cols" :key="c">
      <div class="adm-skeleton h-4" :style="{ width: `${50 + ((r * 7 + c * 13) % 45)}%` }"></div>
    </td>
  </tr>
</template>

<script setup>
defineProps({
  rows: { type: Number, default: 8 },
  cols: { type: Number, default: 5 },
});
</script>
