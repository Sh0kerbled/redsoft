<template>
  <Modal :open="confirmState.open" :title="confirmState.title" width="420px" @close="answerConfirm(false)">
    <p class="text-[#d9d9d9] text-[15px] leading-6 whitespace-pre-line">{{ confirmState.message }}</p>
    <template #footer>
      <button class="adm-btn adm-btn-ghost" @click="answerConfirm(false)">Cancel</button>
      <button
        ref="confirmButton"
        class="adm-btn"
        :class="confirmState.danger ? 'adm-btn-danger' : 'adm-btn-primary'"
        @click="answerConfirm(true)"
      >
        {{ confirmState.confirmLabel }}
      </button>
    </template>
  </Modal>
</template>

<script setup>
import { nextTick, ref, watch } from "vue";
import Modal from "./Modal.vue";
import { confirmState, answerConfirm } from "./confirm";

const confirmButton = ref(null);
watch(
  () => confirmState.open,
  async (open) => {
    if (open) {
      await nextTick();
      confirmButton.value?.focus();
    }
  },
);
</script>
