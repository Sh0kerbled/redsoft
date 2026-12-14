import { reactive } from "vue";

// One dialog at a time; `confirm()` resolves true/false when the user answers.
export const confirmState = reactive({
  open: false,
  title: "",
  message: "",
  confirmLabel: "Confirm",
  danger: false,
  resolve: null,
});

export function confirm({
  title = "Are you sure?",
  message = "",
  confirmLabel = "Confirm",
  danger = true,
} = {}) {
  confirmState.resolve?.(false);
  Object.assign(confirmState, { open: true, title, message, confirmLabel, danger });
  return new Promise((resolve) => {
    confirmState.resolve = resolve;
  });
}

export function answerConfirm(value) {
  confirmState.open = false;
  confirmState.resolve?.(value);
  confirmState.resolve = null;
}
