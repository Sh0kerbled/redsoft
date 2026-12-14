<template>
  <div>
    <PageHeader title="Subscriptions" :subtitle="subtitle">
      <button class="adm-btn adm-btn-ghost" :disabled="exporting" @click="exportCsv">
        <Download class="w-4 h-4" /> {{ exporting ? "Exporting..." : "Export CSV" }}
      </button>
    </PageHeader>

    <div class="adm-card">
      <div class="flex flex-wrap items-center gap-3 p-4 border-b border-[#2c2c2c]">
        <div class="relative flex-1 min-w-[220px]">
          <Search class="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#7a7a7a]" />
          <input
            v-model="filters.search"
            type="search"
            class="adm-input w-full !pl-9"
            placeholder="Search by username or email"
            aria-label="Search subscriptions"
          />
        </div>
        <select v-model="filters.plan" class="adm-input" aria-label="Filter by plan">
          <option value="">Any plan</option>
          <option v-for="p in PLANS" :key="p" :value="p">{{ cap(p) }}</option>
        </select>
        <select v-model="filters.status" class="adm-input" aria-label="Filter by status">
          <option value="">Any status</option>
          <option v-for="s in STATUSES" :key="s" :value="s">{{ cap(s) }}</option>
        </select>
        <button v-if="hasFilters" class="adm-btn adm-btn-ghost" @click="resetFilters">
          <X class="w-4 h-4" /> Clear
        </button>
      </div>

      <ErrorState v-if="error && !items.length" :message="error" :forbidden="forbidden" @retry="load" />

      <div v-else class="overflow-x-auto">
        <table class="adm-table min-w-[900px]">
          <thead>
            <tr>
              <th>User</th>
              <th>Plan</th>
              <th>Status</th>
              <SortHeader label="Expires" field="expires_at" :ordering="filters.ordering" @sort="sortBy" />
              <th>Source</th>
              <SortHeader label="Created" field="created_at" :ordering="filters.ordering" @sort="sortBy" />
              <th class="w-12"><span class="sr-only">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <SkeletonRows v-if="loading && !items.length" :rows="8" :cols="7" />
            <template v-else>
              <tr v-for="s in items" :key="s.id" :class="{ 'opacity-60': loading }">
                <td>
                  <RouterLink :to="`/admin/users/${s.user.id}`" class="block min-w-0 hover:underline">
                    <span class="block text-white font-semibold truncate max-w-[220px]">{{ s.user.username }}</span>
                    <span class="block text-[#9d9d9d] text-[13px] truncate max-w-[220px]">{{ s.user.email }}</span>
                  </RouterLink>
                </td>
                <td>
                  <select
                    class="adm-input adm-input-sm"
                    :value="s.plan"
                    :disabled="saving.has(s.id)"
                    :aria-label="`Plan for ${s.user.username}`"
                    @change="update(s, { plan: $event.target.value }, $event.target)"
                  >
                    <option v-for="p in PLANS" :key="p" :value="p">{{ cap(p) }}</option>
                  </select>
                </td>
                <td>
                  <select
                    class="adm-input adm-input-sm"
                    :value="s.status"
                    :disabled="saving.has(s.id)"
                    :aria-label="`Status for ${s.user.username}`"
                    @change="update(s, { status: $event.target.value }, $event.target)"
                  >
                    <option v-for="st in STATUSES" :key="st" :value="st">{{ cap(st) }}</option>
                  </select>
                </td>
                <td>
                  <input
                    type="date"
                    class="adm-input adm-input-sm"
                    :value="toDateInput(s.expires_at)"
                    :min="todayStr"
                    :disabled="saving.has(s.id)"
                    :aria-label="`Expiry date for ${s.user.username}`"
                    title="Clear the date for no expiry"
                    @change="update(s, { expires_at: fromDateInput($event.target.value) }, $event.target)"
                  />
                </td>
                <td>
                  <Badge v-if="s.is_manual" value="manual" />
                  <span v-else class="text-[#d9d9d9]">PayPal</span>
                </td>
                <td class="whitespace-nowrap text-[#9d9d9d]">{{ formatDate(s.created_at) }}</td>
                <td>
                  <button
                    class="adm-btn adm-btn-danger adm-btn-sm !px-2"
                    :disabled="saving.has(s.id)"
                    :aria-label="`Delete subscription of ${s.user.username}`"
                    @click="remove(s)"
                  >
                    <Trash2 class="w-4 h-4" />
                  </button>
                </td>
              </tr>
            </template>
          </tbody>
        </table>

        <EmptyState
          v-if="!loading && !items.length && !error"
          :icon="CreditCard"
          :title="hasFilters ? 'No subscriptions match these filters' : 'No subscriptions yet'"
          :message="hasFilters ? 'Try a different search or clear the filters.' : ''"
        >
          <button v-if="hasFilters" class="adm-btn adm-btn-ghost adm-btn-sm" @click="resetFilters">
            Clear filters
          </button>
        </EmptyState>
      </div>

      <Pagination v-model:page="page" v-model:size="size" :count="count" class="border-t border-[#2c2c2c]" />
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import { RouterLink } from "vue-router";
import { CreditCard, Download, Search, Trash2, X } from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import { errorMessage } from "@/api/client";
import Badge from "@/components/admin/Badge.vue";
import EmptyState from "@/components/admin/EmptyState.vue";
import ErrorState from "@/components/admin/ErrorState.vue";
import PageHeader from "@/components/admin/PageHeader.vue";
import Pagination from "@/components/admin/Pagination.vue";
import SkeletonRows from "@/components/admin/SkeletonRows.vue";
import SortHeader from "@/components/admin/SortHeader.vue";
import { confirm } from "@/components/admin/confirm";
import { formatDate, formatNumber, fromDateInput, toDateInput, todayUtc } from "@/components/admin/format";
import { toast } from "@/components/admin/toast";
import { useList } from "@/components/admin/useList";

const PLANS = ["pro", "ultimate"];
const STATUSES = ["active", "cancelled", "expired"];
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const todayStr = todayUtc(); // expiry dates can't be set in the past

const { filters, page, size, items, count, loading, error, forbidden, load, sortBy, exportParams } =
  useList(adminApi.subscriptions.list, { plan: "", status: "", ordering: "-created_at" });

const hasFilters = computed(() => !!(filters.search || filters.plan || filters.status));
function resetFilters() {
  Object.assign(filters, { search: "", plan: "", status: "" });
}
const subtitle = computed(() =>
  loading.value && !items.value.length ? "" : `${formatNumber(count.value)} total`,
);

// --- Inline edits ---------------------------------------------------------
const saving = reactive(new Set());

/** Save one changed field; the control reverts if the request fails. */
async function update(sub, change, control) {
  if (saving.has(sub.id)) return;
  saving.add(sub.id);
  try {
    // Send only the field that changed, so a stale row can't overwrite
    // someone else's edit to the other fields (lost update).
    const updated = await adminApi.subscriptions.update(sub.id, change);
    // Keep `user` when the response omits it.
    Object.assign(sub, updated);
    toast.success(`Subscription of ${sub.user.username} updated.`);
  } catch (err) {
    toast.error(errorMessage(err, "Could not update the subscription."));
    // Put the control back to the stored value.
    if (control) {
      control.value =
        "expires_at" in change ? toDateInput(sub.expires_at) : sub["plan" in change ? "plan" : "status"];
    }
  } finally {
    saving.delete(sub.id);
  }
}

async function remove(sub) {
  const ok = await confirm({
    title: "Delete subscription?",
    message: `${sub.user.username} will lose their ${sub.plan} plan. This cannot be undone.`,
    confirmLabel: "Delete",
  });
  if (!ok) return;
  saving.add(sub.id);
  try {
    await adminApi.subscriptions.remove(sub.id);
    toast.success("Subscription deleted.");
    await load();
  } catch (err) {
    toast.error(errorMessage(err, "Could not delete the subscription."));
  } finally {
    saving.delete(sub.id);
  }
}

const exporting = ref(false);
async function exportCsv() {
  exporting.value = true;
  try {
    await adminApi.subscriptions.exportCsv(exportParams());
    toast.success("Export downloaded.");
  } catch (err) {
    toast.error(errorMessage(err, "Export failed."));
  } finally {
    exporting.value = false;
  }
}
</script>
