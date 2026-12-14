import { reactive, ref, watch } from "vue";
import { watchDebounced } from "@vueuse/core";
import { errorMessage } from "@/api/client";
import { isForbidden } from "@/api/admin";

/**
 * Paginated, filterable list backed by a DRF endpoint.
 * `filters` holds query params; `search` is debounced, the rest reload
 * immediately, and any filter change jumps back to page 1.
 */
export function useList(fetcher, initialFilters = {}, { pageSize = 25 } = {}) {
  const filters = reactive({ search: "", ...initialFilters });
  const page = ref(1);
  const size = ref(pageSize);
  const items = ref([]);
  const count = ref(0);
  const loading = ref(true);
  const error = ref("");
  const forbidden = ref(false);
  let requestId = 0;

  async function load() {
    const id = ++requestId;
    loading.value = true;
    error.value = "";
    try {
      const data = await fetcher({
        ...filters,
        page: page.value,
        page_size: size.value,
      });
      if (id !== requestId) return; // a newer request superseded this one
      items.value = data.results ?? data;
      count.value = data.count ?? items.value.length;
    } catch (err) {
      if (id !== requestId) return;
      // Asked for a page past the end (e.g. after deleting rows): step back.
      if (err?.response?.status === 404 && page.value > 1) {
        page.value -= 1;
        return;
      }
      forbidden.value = isForbidden(err);
      error.value = errorMessage(err, "Could not load data.");
    } finally {
      if (id === requestId) loading.value = false;
    }
  }

  const resetAndLoad = () => {
    if (page.value !== 1) page.value = 1;
    else load();
  };

  watchDebounced(() => filters.search, resetAndLoad, { debounce: 350 });
  // Object.keys tracks only the key set, so typing in search doesn't trigger
  // this; the joined string compares by value.
  watch(
    () =>
      Object.keys(filters)
        .filter((k) => k !== "search")
        .map((k) => `${k}=${filters[k] ?? ""}`)
        .join("&"),
    resetAndLoad,
  );
  watch(size, resetAndLoad);
  watch(page, load);

  /** Toggle ordering on a column: field -> -field -> field. */
  function sortBy(field) {
    filters.ordering = filters.ordering === field ? `-${field}` : field;
  }

  load();
  return { filters, page, size, items, count, loading, error, forbidden, load, sortBy };
}
