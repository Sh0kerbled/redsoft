<template>
  <div class="flex flex-col items-center text-center">
    <h2 class="m-0 text-2xl font-bold text-white lg:text-[32px]">
      {{ title }}
    </h2>
    <p
      v-if="subtitle"
      class="m-0 mt-4 max-w-[604px] text-base font-medium text-white lg:text-xl"
    >
      {{ subtitle }}
    </p>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: "" },
});
</script>
