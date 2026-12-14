<template>
  <div>
    <PageHeader title="Users" :subtitle="subtitle">
      <button class="adm-btn adm-btn-ghost" :disabled="exporting" @click="exportCsv">
        <Download class="w-4 h-4" /> {{ exporting ? "Exporting..." : "Export CSV" }}
      </button>
      <button class="adm-btn adm-btn-primary" @click="openCreate">
        <UserPlus class="w-4 h-4" /> Create user
      </button>
    </PageHeader>

    <div class="adm-card">
      <!-- Filters -->
      <div class="flex flex-wrap items-center gap-3 p-4 border-b border-[#2c2c2c]">
        <div class="relative flex-1 min-w-[220px]">
          <Search class="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#7a7a7a]" />
          <input
            v-model="filters.search"
            type="search"
            class="adm-input w-full !pl-9"
            placeholder="Search username, email or name"
            aria-label="Search users"
          />
        </div>
        <select v-model="filters.is_active" class="adm-input" aria-label="Filter by status">
          <option value="">Any status</option>
          <option value="true">Active</option>
          <option value="false">Inactive</option>
        </select>
        <select v-model="filters.is_staff" class="adm-input" aria-label="Filter by role">
          <option value="">Any role</option>
          <option value="true">Staff</option>
          <option value="false">Not staff</option>
        </select>
        <select v-model="filters.plan" class="adm-input" aria-label="Filter by plan">
          <option value="">Any plan</option>
          <option value="basic">Basic</option>
          <option value="pro">Pro</option>
          <option value="ultimate">Ultimate</option>
        </select>
        <button v-if="hasFilters" class="adm-btn adm-btn-ghost" @click="resetFilters">
          <X class="w-4 h-4" /> Clear
        </button>
      </div>

      <!-- Bulk actions -->
      <div
        v-if="selected.length"
        class="flex flex-wrap items-center gap-3 px-4 py-3 bg-[#1a0d0d] border-b border-[#5b0002]"
      >
        <span class="text-[14px] text-white font-semibold">{{ selected.length }} selected</span>
        <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="bulkBusy" @click="bulk('activate')">
          <UserCheck class="w-4 h-4" /> Activate
        </button>
        <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="bulkBusy" @click="bulk('deactivate')">
          <UserX class="w-4 h-4" /> Deactivate
        </button>
        <button
          v-if="isSuperuser"
          class="adm-btn adm-btn-danger adm-btn-sm"
          :disabled="bulkBusy"
          @click="bulk('delete')"
        >
          <Trash2 class="w-4 h-4" /> Delete
        </button>
        <button class="adm-btn adm-btn-ghost adm-btn-sm ml-auto" :disabled="bulkBusy" @click="selected = []">
          Clear selection
        </button>
      </div>

      <ErrorState v-if="error && !items.length" :message="error" :forbidden="forbidden" @retry="load" />

      <div v-else class="overflow-x-auto">
        <table class="adm-table min-w-[860px]">
          <thead>
            <tr>
              <th class="w-10">
                <input
                  ref="allBox"
                  type="checkbox"
                  class="adm-checkbox"
                  aria-label="Select all users on this page"
                  :checked="allSelected"
                  :disabled="!selectable.length || loading"
                  @change="toggleAll"
                />
              </th>
              <SortHeader label="User" field="username" :ordering="filters.ordering" @sort="sortBy" />
              <th>Status</th>
              <th>Plan</th>
              <SortHeader label="Joined" field="date_joined" :ordering="filters.ordering" @sort="sortBy" />
              <SortHeader label="Last login" field="last_login" :ordering="filters.ordering" @sort="sortBy" />
            </tr>
          </thead>
          <tbody>
            <SkeletonRows v-if="loading && !items.length" :rows="8" :cols="6" />
            <template v-else>
            <tr
              v-for="u in items"
              :key="u.id"
              class="cursor-pointer"
              :class="{ 'opacity-60': loading }"
              @click="router.push(`/admin/users/${u.id}`)"
            >
              <td @click.stop>
                <input
                  type="checkbox"
                  class="adm-checkbox"
                  :aria-label="`Select ${u.username}`"
                  :checked="selected.includes(u.id)"
                  :disabled="!bulkSelectable(u)"
                  :title="bulkBlockedReason(u)"
                  @change="toggleOne(u.id)"
                />
              </td>
              <td>
                <RouterLink
                  :to="`/admin/users/${u.id}`"
                  class="flex items-center gap-3 min-w-0"
                  @click.stop
                >
                  <span class="w-9 h-9 rounded-full bg-[#1f1e1e] border border-[#434343] flex items-center justify-center text-[14px] font-bold shrink-0 text-white">
                    {{ (u.username || "?")[0].toUpperCase() }}
                  </span>
                  <span class="min-w-0">
                    <span class="block text-white font-semibold truncate max-w-[240px]">{{ u.username }}</span>
                    <span class="block text-[#9d9d9d] text-[13px] truncate max-w-[240px]">{{ u.email }}</span>
                  </span>
                </RouterLink>
              </td>
              <td>
                <div class="flex flex-wrap gap-1.5">
                  <Badge :value="u.is_active ? 'active' : 'inactive'" />
                  <Badge v-if="u.is_superuser" value="superuser" />
                  <Badge v-else-if="u.is_staff" value="staff" />
                </div>
              </td>
              <td>
                <Badge :value="u.effective_plan || 'basic'" />
              </td>
              <td class="whitespace-nowrap">{{ formatDate(u.date_joined) }}</td>
              <td class="whitespace-nowrap text-[#9d9d9d]">{{ timeAgo(u.last_login) }}</td>
            </tr>
            </template>
          </tbody>
        </table>

        <EmptyState
          v-if="!loading && !items.length && !error"
          :icon="Users"
          :title="hasFilters ? 'No users match these filters' : 'No users yet'"
          :message="hasFilters ? 'Try a different search or clear the filters.' : ''"
        >
          <button v-if="hasFilters" class="adm-btn adm-btn-ghost adm-btn-sm" @click="resetFilters">
            Clear filters
          </button>
        </EmptyState>
      </div>

      <Pagination v-model:page="page" v-model:size="size" :count="count" class="border-t border-[#2c2c2c]" />
    </div>

    <!-- Create user -->
    <Modal :open="createOpen" title="Create user" @close="closeCreate">
      <form id="create-user-form" class="flex flex-col gap-4" novalidate @submit.prevent="createUser">
        <Field label="Username" :error="errors.username" for-id="cu-username">
          <input id="cu-username" v-model.trim="form.username" class="adm-input w-full" autocomplete="off" />
        </Field>
        <Field label="Email" :error="errors.email" for-id="cu-email">
          <input id="cu-email" v-model.trim="form.email" type="email" class="adm-input w-full" autocomplete="off" />
        </Field>
        <Field label="Password" :error="errors.password" for-id="cu-password">
          <input
            id="cu-password"
            v-model="form.password"
            type="password"
            class="adm-input w-full"
            autocomplete="new-password"
          />
        </Field>
        <div v-if="isSuperuser" class="flex items-center justify-between gap-4">
          <div>
            <p class="text-white text-[14px] font-semibold">Staff access</p>
            <p class="text-[#9d9d9d] text-[13px]">Can sign in to this admin panel.</p>
          </div>
          <Toggle v-model="form.is_staff" aria-label="Staff access" />
        </div>
        <p v-if="errors.is_staff" class="text-[13px] text-red-400">{{ errors.is_staff }}</p>
      </form>
      <template #footer>
        <button class="adm-btn adm-btn-ghost" :disabled="creating" @click="closeCreate">Cancel</button>
        <button type="submit" form="create-user-form" class="adm-btn adm-btn-primary" :disabled="creating">
          {{ creating ? "Creating..." : "Create user" }}
        </button>
      </template>
    </Modal>
  </div>
</template>

<script setup>
import { computed, ref, reactive, watch } from "vue";
import { RouterLink, useRouter } from "vue-router";
import {
  Download,
  Search,
  Trash2,
  UserCheck,
  UserPlus,
  Users,
  UserX,
  X,
} from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import { errorMessage } from "@/api/client";
import { auth, isSuperuser } from "@/auth";
import Badge from "@/components/admin/Badge.vue";
import EmptyState from "@/components/admin/EmptyState.vue";
import ErrorState from "@/components/admin/ErrorState.vue";
import Field from "@/components/admin/Field.vue";
import Modal from "@/components/admin/Modal.vue";
import PageHeader from "@/components/admin/PageHeader.vue";
import Pagination from "@/components/admin/Pagination.vue";
import SkeletonRows from "@/components/admin/SkeletonRows.vue";
import SortHeader from "@/components/admin/SortHeader.vue";
import Toggle from "@/components/admin/Toggle.vue";
import { confirm } from "@/components/admin/confirm";
import { canManageUser } from "@/components/admin/permissions";
import { useFormErrors } from "@/components/admin/errors";
import { formatDate, formatNumber, timeAgo } from "@/components/admin/format";
import { toast } from "@/components/admin/toast";
import { useList } from "@/components/admin/useList";

const router = useRouter();

const DEFAULTS = { is_active: "", is_staff: "", plan: "", ordering: "-date_joined" };
const { filters, page, size, items, count, loading, error, forbidden, load, sortBy, exportParams } =
  useList(adminApi.users.list, DEFAULTS);

const hasFilters = computed(
  () => !!filters.search || ["is_active", "is_staff", "plan"].some((k) => filters[k]),
);
function resetFilters() {
  Object.assign(filters, { search: "", is_active: "", is_staff: "", plan: "" });
}
const subtitle = computed(() =>
  loading.value && !items.value.length ? "" : `${formatNumber(count.value)} total`,
);

// --- Selection (current page only) ---------------------------------------
const selected = ref([]);
const isSelf = (u) => u.username === auth.username;
// Mirrors the server: no bulk actions on yourself, nor (unless superuser) on other staff.
const bulkSelectable = (u) => !isSelf(u) && canManageUser(u);
const bulkBlockedReason = (u) =>
  isSelf(u)
    ? "You cannot apply bulk actions to yourself"
    : !canManageUser(u)
      ? "Only superusers can change other staff accounts"
      : "";
const selectable = computed(() => items.value.filter(bulkSelectable));
const allSelected = computed(
  () => selectable.value.length > 0 && selectable.value.every((u) => selected.value.includes(u.id)),
);
const allBox = ref(null);
watch([selected, items], () => {
  if (allBox.value) {
    allBox.value.indeterminate = selected.value.length > 0 && !allSelected.value;
  }
});
// A new page / filter / reload invalidates the selection.
watch(items, () => (selected.value = []));

function toggleAll() {
  selected.value = allSelected.value ? [] : selectable.value.map((u) => u.id);
}
function toggleOne(id) {
  selected.value = selected.value.includes(id)
    ? selected.value.filter((x) => x !== id)
    : [...selected.value, id];
}

const BULK = {
  activate: { verb: "Activate", done: "activated", danger: false },
  deactivate: { verb: "Deactivate", done: "deactivated", danger: true },
  delete: { verb: "Delete", done: "deleted", danger: true },
};
const bulkBusy = ref(false);
async function bulk(action) {
  if (bulkBusy.value || !selected.value.length) return;
  const meta = BULK[action];
  const n = selected.value.length;
  const noun = n === 1 ? "user" : "users";
  const ok = await confirm({
    title: `${meta.verb} ${n} ${noun}?`,
    message:
      action === "delete"
        ? `This permanently deletes ${n} ${noun} and their subscriptions. This cannot be undone.`
        : `${meta.verb} ${n} selected ${noun}?`,
    confirmLabel: meta.verb,
    danger: meta.danger,
  });
  if (!ok) return;
  bulkBusy.value = true;
  try {
    const res = await adminApi.users.bulk(selected.value, action);
    const affected = res?.affected ?? n;
    toast.success(`${affected} ${affected === 1 ? "user" : "users"} ${meta.done}.`);
    selected.value = [];
    await load();
  } catch (err) {
    toast.error(errorMessage(err, `Could not ${action} users.`));
  } finally {
    bulkBusy.value = false;
  }
}

// --- CSV export -----------------------------------------------------------
const exporting = ref(false);
async function exportCsv() {
  exporting.value = true;
  try {
    await adminApi.users.exportCsv(exportParams());
    toast.success("Export downloaded.");
  } catch (err) {
    toast.error(errorMessage(err, "Export failed."));
  } finally {
    exporting.value = false;
  }
}

// --- Create user ----------------------------------------------------------
const createOpen = ref(false);
const creating = ref(false);
const form = reactive({ username: "", email: "", password: "", is_staff: false });
const { errors, clear, fail } = useFormErrors(["username", "email", "password", "is_staff"]);

function openCreate() {
  Object.assign(form, { username: "", email: "", password: "", is_staff: false });
  clear();
  createOpen.value = true;
}
function closeCreate() {
  if (!creating.value) createOpen.value = false;
}
async function createUser() {
  if (creating.value) return;
  clear();
  // Cheap client-side checks; the backend validates everything again.
  if (!form.username) errors.username = "Username is required.";
  if (!form.email) errors.email = "Email is required.";
  if (!form.password) errors.password = "Password is required.";
  if (errors.username || errors.email || errors.password) return;

  creating.value = true;
  try {
    const body = { username: form.username, email: form.email, password: form.password };
    if (isSuperuser.value && form.is_staff) body.is_staff = true;
    const user = await adminApi.users.create(body);
    toast.success(`User ${user?.username || form.username} created.`);
    createOpen.value = false;
    await load();
  } catch (err) {
    fail(err, "Could not create the user.");
  } finally {
    creating.value = false;
  }
}
</script>
