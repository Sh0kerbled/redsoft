<template>
  <div>
    <PageHeader title="Audit log" :subtitle="subtitle">
      <button class="adm-btn adm-btn-ghost" :disabled="loading" @click="load">
        <RotateCw class="w-4 h-4" :class="{ 'animate-spin': loading }" /> Refresh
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
            placeholder="Search actor or target"
            aria-label="Search audit log by actor or target"
          />
        </div>
        <select v-model="filters.action" class="adm-input w-[240px]" aria-label="Filter by action">
          <option value="">Any action</option>
          <option v-for="a in ACTIONS" :key="a" :value="a">{{ a }}</option>
        </select>
        <button v-if="hasFilters" class="adm-btn adm-btn-ghost" @click="resetFilters">
          <X class="w-4 h-4" /> Clear
        </button>
      </div>

      <ErrorState v-if="error && !items.length" :message="error" :forbidden="forbidden" @retry="load" />

      <div v-else class="overflow-x-auto">
        <table class="adm-table min-w-[820px]">
          <thead>
            <tr>
              <th class="w-10"><span class="sr-only">Details</span></th>
              <th>When</th>
              <th>Actor</th>
              <th>Action</th>
              <th>Target</th>
              <th>IP</th>
            </tr>
          </thead>
          <tbody>
            <SkeletonRows v-if="loading && !items.length" :rows="10" :cols="6" />
            <template v-else>
              <template v-for="a in items" :key="a.id">
                <tr
                  class="cursor-pointer"
                  :class="{ 'opacity-60': loading }"
                  @click="toggle(a.id)"
                >
                  <td>
                    <button
                      class="text-[#9d9d9d] hover:text-white"
                      :aria-expanded="expanded.has(a.id)"
                      :aria-label="expanded.has(a.id) ? 'Hide details' : 'Show details'"
                      @click.stop="toggle(a.id)"
                    >
                      <ChevronDown
                        class="w-4 h-4 transition-transform"
                        :class="{ '-rotate-90': !expanded.has(a.id) }"
                      />
                    </button>
                  </td>
                  <td class="whitespace-nowrap">
                    <span class="block text-white">{{ formatDateTime(a.created_at) }}</span>
                    <span class="block text-[12px] text-[#7a7a7a]">{{ timeAgo(a.created_at) }}</span>
                  </td>
                  <td>
                    <RouterLink
                      v-if="a.actor?.id"
                      :to="`/admin/users/${a.actor.id}`"
                      class="text-white hover:underline"
                      @click.stop
                    >
                      {{ a.actor.username }}
                    </RouterLink>
                    <!-- Account deleted since: the backend keeps the username snapshot. -->
                    <span v-else-if="a.actor" class="text-white" title="This account no longer exists">
                      {{ a.actor.username }}
                      <span class="text-[12px] text-[#7a7a7a]">(deleted)</span>
                    </span>
                    <span v-else class="text-[#7a7a7a]">system</span>
                  </td>
                  <td>
                    <span class="text-white font-semibold">{{ humanizeAction(a.action) }}</span>
                    <span class="block text-[12px] text-[#7a7a7a]">{{ a.action }}</span>
                  </td>
                  <td>
                    <RouterLink
                      v-if="a.target_type === 'user' && isId(a.target_id)"
                      :to="`/admin/users/${a.target_id}`"
                      class="hover:underline"
                      @click.stop
                    >
                      {{ a.target_repr || `user #${a.target_id}` }}
                    </RouterLink>
                    <span v-else>{{ a.target_repr || "—" }}</span>
                    <span v-if="a.target_type" class="block text-[12px] text-[#7a7a7a]">{{ a.target_type }}</span>
                  </td>
                  <td class="text-[#9d9d9d] whitespace-nowrap">{{ a.ip || "—" }}</td>
                </tr>
                <tr v-if="expanded.has(a.id)" class="!bg-[#0d0d0d]">
                  <td></td>
                  <td colspan="5">
                    <p class="adm-label">Details</p>
                    <!-- Rendered as text only; never as HTML. -->
                    <pre
                      class="p-4 rounded-[12px] bg-black border border-[#2c2c2c] text-[12px] leading-5 text-[#d9d9d9] overflow-x-auto whitespace-pre-wrap break-words"
                    >{{ pretty(a.details) }}</pre>
                  </td>
                </tr>
              </template>
            </template>
          </tbody>
        </table>

        <EmptyState
          v-if="!loading && !items.length && !error"
          :icon="ScrollText"
          :title="hasFilters ? 'No entries match these filters' : 'No audit entries yet'"
          :message="hasFilters ? 'Try a different search or clear the filters.' : 'Admin actions will show up here.'"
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
import { computed, reactive, watch } from "vue";
import { RouterLink } from "vue-router";
import { ChevronDown, RotateCw, ScrollText, Search, X } from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import EmptyState from "@/components/admin/EmptyState.vue";
import ErrorState from "@/components/admin/ErrorState.vue";
import PageHeader from "@/components/admin/PageHeader.vue";
import Pagination from "@/components/admin/Pagination.vue";
import SkeletonRows from "@/components/admin/SkeletonRows.vue";
import { formatDateTime, formatNumber, humanizeAction, timeAgo } from "@/components/admin/format";
import { useList } from "@/components/admin/useList";

const { filters, page, size, items, count, loading, error, forbidden, load } = useList(
  adminApi.auditLog.list,
  { action: "" },
  { debounced: ["search", "action"] },
);

const hasFilters = computed(() => !!(filters.search || filters.action));
function resetFilters() {
  Object.assign(filters, { search: "", action: "" });
}
const subtitle = computed(() =>
  loading.value && !items.value.length ? "" : `${formatNumber(count.value)} entries`,
);

// Every action the backend records (adminpanel/views.py).
const ACTIONS = [
  "user.create",
  "user.update",
  "user.delete",
  "user.set_password",
  "user.grant_subscription",
  "user.revoke_subscription",
  "user.bulk_activate",
  "user.bulk_deactivate",
  "user.bulk_delete",
  "user.export",
  "subscription.update",
  "subscription.delete",
  "subscription.export",
];

// --- Expandable rows ---------------------------------------------------------
const expanded = reactive(new Set());
const toggle = (id) => (expanded.has(id) ? expanded.delete(id) : expanded.add(id));
watch(items, () => expanded.clear());

const isId = (v) => /^\d+$/.test(String(v ?? ""));
function pretty(details) {
  if (details == null || details === "") return "(no details)";
  try {
    return JSON.stringify(typeof details === "string" ? JSON.parse(details) : details, null, 2);
  } catch {
    return String(details);
  }
}
</script>
