<template>
  <component
    :is="tag"
    v-bind="tagProps"
    :class="[
      'inline-flex cursor-pointer items-center justify-center whitespace-nowrap rounded-btn transition-colors',
      variant === 'primary'
        ? 'bg-primary text-white hover:bg-primary-90'
        : 'border border-primary text-primary hover:bg-primary hover:text-white',
      glow && 'shadow-primary-glow',
    ]"
  >
    <slot />
  </component>
</template>

<script setup>
import { computed } from "vue";
import { RouterLink } from "vue-router";

// Primary call-to-action. Renders a RouterLink when `to` is set, an <a> when
// `href` is set, otherwise a <button>. Size (padding / font size / weight) is
// intentionally left to the caller, e.g. class="px-10 py-4 text-xl font-bold".
const props = defineProps({
  variant: { type: String, default: "primary", validator: (v) => ["primary", "outline"].includes(v) },
  glow: { type: Boolean, default: false },
  to: { type: [String, Object], default: undefined },
  href: { type: String, default: undefined },
});

const tag = computed(() => (props.to ? RouterLink : props.href ? "a" : "button"));
const tagProps = computed(() => {
  if (props.to) return { to: props.to };
  if (props.href) return { href: props.href };
  return { type: "button" };
});
</script>
