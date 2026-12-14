import { onMounted, ref } from "vue";
import { errorMessage } from "@/api/client";
import { isForbidden } from "@/api/admin";

/** Load a single (non-list) resource with loading / error / 403 / 404 state. */
export function useResource(fetcher, { immediate = true } = {}) {
  const data = ref(null);
  const loading = ref(true);
  const error = ref("");
  const forbidden = ref(false);
  const notFound = ref(false);
  let requestId = 0;

  async function load({ silent = false } = {}) {
    const id = ++requestId;
    if (!silent) loading.value = true;
    error.value = "";
    try {
      const result = await fetcher();
      if (id !== requestId) return;
      data.value = result;
      forbidden.value = false;
      notFound.value = false;
    } catch (err) {
      if (id !== requestId) return;
      forbidden.value = isForbidden(err);
      notFound.value = err?.response?.status === 404;
      error.value = errorMessage(err, "Could not load data.");
    } finally {
      if (id === requestId) loading.value = false;
    }
  }

  if (immediate) onMounted(load);
  return { data, loading, error, forbidden, notFound, load };
}
