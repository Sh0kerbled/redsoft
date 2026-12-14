<template>
  <div class="flex w-full flex-col gap-2">
    <label :for="id" class="sr-only">{{ label }}</label>
    <div
      class="flex h-14 items-center rounded-[20px] border px-5 transition-colors focus-within:border-ink-50 sm:h-[72px] sm:px-6"
      :class="
        error
          ? 'border-red-500 bg-[#3a1a1a]'
          : 'border-transparent bg-ink-90'
      "
    >
      <input
        :id="id"
        :value="modelValue"
        :type="isPassword && revealed ? 'text' : type"
        :name="name"
        :autocomplete="autocomplete"
        :placeholder="label"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="error ? `${id}-error` : undefined"
        class="min-w-0 flex-1 bg-transparent text-base text-white outline-none placeholder:text-white/50 sm:text-xl"
        @input="$emit('update:modelValue', $event.target.value)"
      />
      <button
        v-if="isPassword"
        type="button"
        class="ml-2 flex size-8 shrink-0 cursor-pointer items-center justify-center rounded-md text-white/50 transition-colors hover:text-white focus-visible:outline-2 focus-visible:outline-white"
        :aria-label="revealed ? t('auth.hidePassword') : t('auth.showPassword')"
        :aria-pressed="revealed"
        @click="revealed = !revealed"
      >
        <EyeOff v-if="revealed" class="size-5" aria-hidden="true" />
        <Eye v-else class="size-5" aria-hidden="true" />
      </button>
    </div>
    <p
      v-if="error"
      :id="`${id}-error`"
      class="m-0 ml-2 text-sm text-red-400"
    >
      {{ error }}
    </p>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import { useI18n } from "vue-i18n";
import { Eye, EyeOff } from "lucide-vue-next";

const props = defineProps({
  modelValue: { type: String, default: "" },
  id: { type: String, required: true },
  label: { type: String, required: true },
  type: { type: String, default: "text" },
  name: { type: String, default: undefined },
  autocomplete: { type: String, default: undefined },
  error: { type: String, default: "" },
});
defineEmits(["update:modelValue"]);

const { t } = useI18n();
const isPassword = computed(() => props.type === "password");
const revealed = ref(false);
</script>
