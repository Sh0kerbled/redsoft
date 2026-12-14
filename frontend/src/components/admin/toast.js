import { reactive } from "vue";

export const toasts = reactive([]);
let nextId = 1;

function push(type, message, timeout = 4000) {
  const id = nextId++;
  toasts.push({ id, type, message });
  if (timeout) setTimeout(() => dismissToast(id), timeout);
}

export function dismissToast(id) {
  const index = toasts.findIndex((t) => t.id === id);
  if (index !== -1) toasts.splice(index, 1);
}

export const toast = {
  success: (message) => push("success", message),
  error: (message) => push("error", message, 6000),
  info: (message) => push("info", message),
};
