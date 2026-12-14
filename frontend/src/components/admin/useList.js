import { reactive, ref, watch } from "vue";
import { watchDebounced } from "@vueuse/core";
import { useRoute, useRouter } from "vue-router";
import { errorMessage } from "@/api/client";
import { isForbidden } from "@/api/admin";

export const PAGE_SIZES = [10, 25, 50, 100];

/**
 * Paginated, filterable list backed by a DRF endpoint.
 *
 * - `defaults` lists every filter key with its default value (strings). `search`
 *   is always present. Keys in `debounced` (default: just `search`) reload 300 ms
 *   after the last keystroke; the other filters reload immediately. Any filter
 *   change jumps back to page 1.
 * - With `syncQuery` (default) the filters, page and page size mirror the URL
 *   query (`router.replace`), so a reload or the back button restores them.
 *   Values equal to their default are left out of the URL.
 */
export function useList(
  fetcher,
  defaults = {},
  { pageSize = 25, syncQuery = true, debounced = ["search"] } = {},
) {
  const route = useRoute();
  const router = useRouter();
  const base = { search: "", ...defaults };

  const fromQuery = (key, fallback) => {
    if (!syncQuery) return fallback;
    const v = route.query[key];
    return typeof v === "string" ? v : fallback;
  };

  const filters = reactive(
    Object.fromEntries(
      Object.entries(base).map(([k, v]) => [k, fromQuery(k, v)]),
    ),
  );
  const startPage = Number.parseInt(fromQuery("page", "1"), 10);
  const startSize = Number.parseInt(fromQuery("page_size", ""), 10);
  const page = ref(startPage > 0 ? startPage : 1);
  const size = ref(PAGE_SIZES.includes(startSize) ? startSize : pageSize);

  const items = ref([]);
  const count = ref(0);
  const loading = ref(true);
  const error = ref("");
  const forbidden = ref(false);
  let requestId = 0;

  function writeQuery() {
    if (!syncQuery) return;
    const query = {};
    for (const [k, def] of Object.entries(base)) {
      if (filters[k] !== def && filters[k] != null) query[k] = String(filters[k]);
    }
    if (page.value > 1) query.page = String(page.value);
    if (size.value !== pageSize) query.page_size = String(size.value);
    const same =
      JSON.stringify(query) ===
      JSON.stringify(
        Object.fromEntries(
          Object.entries(route.query).filter(([, v]) => typeof v === "string"),
        ),
      );
    if (!same) router.replace({ query }).catch(() => {});
  }

  async function load() {
    const id = ++requestId;
    loading.value = true;
    error.value = "";
    writeQuery();
    try {
      const data = await fetcher({
        ...filters,
        page: page.value,
        page_size: size.value,
      });
      if (id !== requestId) return; // a newer request superseded this one
      items.value = data.results ?? data;
      count.value = data.count ?? items.value.length;
      forbidden.value = false;
      // Landed past the last page (e.g. after deleting rows): step back.
      if (!items.value.length && count.value > 0 && page.value > 1) {
        page.value = Math.max(1, Math.ceil(count.value / size.value));
        return;
      }
    } catch (err) {
      if (id !== requestId) return;
      // DRF answers 404 for a page past the end.
      if (err?.response?.status === 404 && page.value > 1) {
        page.value = 1;
        return;
      }
      forbidden.value = isForbidden(err);
      error.value = errorMessage(err, "Could not load data.");
    } finally {
      if (id === requestId) loading.value = false;
    }
  }

  const resetAndLoad = () => {
    if (page.value !== 1) page.value = 1; // the page watcher reloads
    else load();
  };

  watchDebounced(
    () => debounced.map((k) => filters[k]).join("\u0000"),
    resetAndLoad,
    { debounce: 300 },
  );
  // Joined into one string so the watcher compares by value and so typing in
  // the debounced fields (handled above) doesn't trigger it.
  watch(
    () =>
      Object.keys(filters)
        .filter((k) => !debounced.includes(k))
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

  /** Current filters without paging, for CSV export. */
  const exportParams = () => ({ ...filters });

  load();
  return {
    filters,
    page,
    size,
    items,
    count,
    loading,
    error,
    forbidden,
    load,
    sortBy,
    exportParams,
  };
}
