<template>
  <div>
    <RouterLink
      to="/admin/users"
      class="inline-flex items-center gap-2 text-[14px] text-[#9d9d9d] hover:text-white mb-4"
    >
      <ArrowLeft class="w-4 h-4" /> All users
    </RouterLink>

    <!-- Loading -->
    <div v-if="loading && !user" class="flex flex-col gap-4">
      <div class="adm-skeleton h-10 w-64"></div>
      <div class="adm-skeleton h-[260px]"></div>
      <div class="adm-skeleton h-[160px]"></div>
    </div>

    <!-- Not found / error / forbidden -->
    <div v-else-if="!user" class="adm-card">
      <EmptyState
        v-if="notFound"
        :icon="UserX"
        title="User not found"
        message="This user may have been deleted."
      >
        <RouterLink to="/admin/users" class="adm-btn adm-btn-ghost adm-btn-sm">Back to users</RouterLink>
      </EmptyState>
      <ErrorState v-else :message="error" :forbidden="forbidden" @retry="load" />
    </div>

    <template v-else>
      <PageHeader :title="user.username" :subtitle="user.email">
        <Badge :value="user.is_active ? 'active' : 'inactive'" />
        <Badge v-if="user.is_superuser" value="superuser" />
        <Badge v-else-if="user.is_staff" value="staff" />
        <button
          v-if="canDelete"
          class="adm-btn adm-btn-danger"
          :disabled="busy.delete"
          @click="removeUser"
        >
          <Trash2 class="w-4 h-4" /> Delete user
        </button>
      </PageHeader>

      <p
        v-if="!canManage"
        class="adm-card p-4 mb-4 text-[14px] text-[#d9d9d9]"
        role="status"
      >
        This is another staff account. Only superusers can change it.
      </p>

      <div class="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div class="xl:col-span-2 flex flex-col gap-4">
          <!-- Profile -->
          <form class="adm-card p-6" novalidate @submit.prevent="saveProfile">
            <fieldset :disabled="!canManage" class="contents">
            <h2 class="text-white font-semibold text-[18px] mb-4">Profile</h2>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Field label="Username" :error="profileErrors.username" for-id="f-username">
                <input id="f-username" v-model.trim="profile.username" class="adm-input w-full" />
              </Field>
              <Field label="Email" :error="profileErrors.email" for-id="f-email">
                <input id="f-email" v-model.trim="profile.email" type="email" class="adm-input w-full" />
              </Field>
              <Field label="First name" :error="profileErrors.first_name" for-id="f-first">
                <input id="f-first" v-model.trim="profile.first_name" class="adm-input w-full" />
              </Field>
              <Field label="Last name" :error="profileErrors.last_name" for-id="f-last">
                <input id="f-last" v-model.trim="profile.last_name" class="adm-input w-full" />
              </Field>
            </div>
            <div class="flex items-center justify-between gap-4 mt-5">
              <p class="text-[13px] text-[#7a7a7a]">
                Joined {{ formatDateTime(user.date_joined) }} · Last login {{ timeAgo(user.last_login) }}
              </p>
              <button type="submit" class="adm-btn adm-btn-primary" :disabled="busy.profile || !profileDirty">
                {{ busy.profile ? "Saving..." : "Save changes" }}
              </button>
            </div>
            </fieldset>
          </form>

          <!-- Access -->
          <div class="adm-card p-6">
            <h2 class="text-white font-semibold text-[18px] mb-4">Access</h2>
            <div class="flex flex-col divide-y divide-[#2c2c2c]">
              <div class="flex items-center justify-between gap-4 pb-4">
                <div>
                  <p class="text-white text-[15px] font-semibold">Active</p>
                  <p class="text-[#9d9d9d] text-[13px]">
                    {{ isSelf ? "You cannot deactivate your own account." : "Inactive users cannot sign in." }}
                  </p>
                </div>
                <Toggle
                  :model-value="user.is_active"
                  :disabled="isSelf || !canManage || busy.active"
                  aria-label="Active"
                  @update:model-value="setActive"
                />
              </div>
              <div class="flex items-center justify-between gap-4 pt-4">
                <div>
                  <p class="text-white text-[15px] font-semibold">Staff</p>
                  <p class="text-[#9d9d9d] text-[13px]">
                    {{
                      isSelf
                        ? "You cannot change your own staff status."
                        : !isSuperuser
                          ? "Only superusers can change staff status."
                          : "Staff can sign in to this admin panel."
                    }}
                  </p>
                </div>
                <Toggle
                  :model-value="user.is_staff"
                  :disabled="!isSuperuser || isSelf || !canManage || busy.staff"
                  aria-label="Staff"
                  @update:model-value="setStaff"
                />
              </div>
            </div>
          </div>

          <!-- Password -->
          <form class="adm-card p-6" novalidate @submit.prevent="savePassword">
            <h2 class="text-white font-semibold text-[18px] mb-1">Set password</h2>
            <p class="text-[#9d9d9d] text-[13px] mb-4">Replaces the user's password immediately.</p>
            <fieldset :disabled="!canManage" class="contents">
            <div class="flex flex-wrap items-start gap-3">
              <Field class="flex-1 min-w-[220px]" :error="passwordErrors.password">
                <input
                  v-model="password"
                  type="password"
                  class="adm-input w-full"
                  autocomplete="new-password"
                  placeholder="New password"
                  aria-label="New password"
                />
              </Field>
              <button type="submit" class="adm-btn adm-btn-ghost" :disabled="busy.password || !password">
                <KeyRound class="w-4 h-4" /> {{ busy.password ? "Saving..." : "Set password" }}
              </button>
            </div>
            </fieldset>
          </form>
        </div>

        <div class="flex flex-col gap-4">
          <!-- Subscription -->
          <div class="adm-card p-6">
            <h2 class="text-white font-semibold text-[18px] mb-4">Subscription</h2>
            <template v-if="sub">
              <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-3 text-[14px]">
                <dt class="text-[#9d9d9d]">Plan</dt>
                <dd><Badge :value="sub.plan" /></dd>
                <dt class="text-[#9d9d9d]">Status</dt>
                <dd><Badge :value="sub.status" /></dd>
                <dt class="text-[#9d9d9d]">Expires</dt>
                <dd class="text-white">{{ sub.expires_at ? formatDate(sub.expires_at) : "Never" }}</dd>
                <dt class="text-[#9d9d9d]">Source</dt>
                <dd>
                  <Badge v-if="sub.is_manual" value="manual" />
                  <span v-else class="text-white">PayPal</span>
                </dd>
                <dt class="text-[#9d9d9d]">Started</dt>
                <dd class="text-white">{{ formatDate(sub.created_at) }}</dd>
                <template v-if="sub.paypal_subscription_id">
                  <dt class="text-[#9d9d9d]">PayPal ID</dt>
                  <dd class="text-white break-all text-[13px]">{{ sub.paypal_subscription_id }}</dd>
                </template>
              </dl>
              <button
                class="adm-btn adm-btn-danger w-full mt-5"
                :disabled="busy.revoke || !canManage"
                @click="revoke"
              >
                <Ban class="w-4 h-4" /> {{ busy.revoke ? "Revoking..." : "Revoke subscription" }}
              </button>
            </template>
            <p v-else class="text-[#9d9d9d] text-[14px]">No subscription. This user is on the free Basic plan.</p>

            <form class="mt-5 pt-5 border-t border-[#2c2c2c]" novalidate @submit.prevent="grant()">
              <fieldset :disabled="!canManage" class="flex flex-col gap-4 min-w-0">
              <h3 class="text-white font-semibold text-[15px]">
                {{ sub ? "Replace with manual grant" : "Grant subscription" }}
              </h3>
              <Field label="Plan" :error="grantErrors.plan" for-id="g-plan">
                <select id="g-plan" v-model="grantForm.plan" class="adm-input w-full">
                  <option value="pro">Pro</option>
                  <option value="ultimate">Ultimate</option>
                </select>
              </Field>
              <Field
                label="Expires (optional)"
                :error="grantErrors.expires_at"
                hint="Leave empty for no expiry."
                for-id="g-exp"
              >
                <input id="g-exp" v-model="grantForm.expires" type="date" :min="todayStr" class="adm-input w-full" />
              </Field>
              <button type="submit" class="adm-btn adm-btn-primary" :disabled="busy.grant">
                <Gift class="w-4 h-4" /> {{ busy.grant ? "Granting..." : "Grant" }}
              </button>
              </fieldset>
            </form>
          </div>
        </div>
      </div>

      <!-- Audit -->
      <div class="adm-card mt-4 overflow-hidden">
        <div class="flex items-center justify-between px-6 pt-5 pb-3">
          <h2 class="text-white font-semibold text-[18px]">Audit entries</h2>
          <RouterLink
            :to="{ path: '/admin/audit-log', query: { search: user.username } }"
            class="text-[13px] text-[#9d9d9d] hover:text-white"
          >
            View in audit log
          </RouterLink>
        </div>
        <div v-if="audit.loading" class="px-6 pb-5 flex flex-col gap-3">
          <div v-for="n in 3" :key="n" class="adm-skeleton h-9"></div>
        </div>
        <div v-else-if="audit.error" class="px-6 pb-5 text-[14px] text-[#9d9d9d]">
          Could not load audit entries.
          <button class="underline hover:text-white ml-1" @click="loadAudit">Retry</button>
        </div>
        <EmptyState v-else-if="!audit.items.length" :icon="ScrollText" title="No audit entries for this user" />
        <ul v-else class="pb-2">
          <li
            v-for="a in audit.items"
            :key="a.id"
            class="flex items-start gap-3 px-6 py-3 border-t border-[#1a1a1a]"
          >
            <span class="w-2 h-2 rounded-full bg-[#8b0000] mt-2 shrink-0"></span>
            <span class="min-w-0 flex-1">
              <span class="block text-white text-[14px] font-semibold">{{ humanizeAction(a.action) }}</span>
              <span class="block text-[#9d9d9d] text-[13px] truncate">
                by {{ a.actor?.username || "system" }}<template v-if="a.target_repr"> on {{ a.target_repr }}</template>
              </span>
            </span>
            <span class="text-[12px] text-[#7a7a7a] whitespace-nowrap" :title="formatDateTime(a.created_at)">
              {{ timeAgo(a.created_at) }}
            </span>
          </li>
        </ul>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { ArrowLeft, Ban, Gift, KeyRound, ScrollText, Trash2, UserX } from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import { errorMessage } from "@/api/client";
import { auth, isSuperuser, setUser } from "@/auth";
import Badge from "@/components/admin/Badge.vue";
import EmptyState from "@/components/admin/EmptyState.vue";
import ErrorState from "@/components/admin/ErrorState.vue";
import Field from "@/components/admin/Field.vue";
import PageHeader from "@/components/admin/PageHeader.vue";
import Toggle from "@/components/admin/Toggle.vue";
import { confirm } from "@/components/admin/confirm";
import { useFormErrors } from "@/components/admin/errors";
import {
  formatDate,
  formatDateTime,
  fromDateInput,
  humanizeAction,
  timeAgo,
  todayUtc,
} from "@/components/admin/format";
import { canManageUser } from "@/components/admin/permissions";
import { toast } from "@/components/admin/toast";
import { useResource } from "@/components/admin/useResource";

const props = defineProps({ id: { type: String, required: true } });
const router = useRouter();

const { data: user, loading, error, forbidden, notFound, load } = useResource(() =>
  adminApi.users.get(props.id),
);

const sub = computed(() => user.value?.subscription || null);
// UI hints only: the backend enforces all of this too.
const isSelf = computed(() => !!user.value && user.value.username === auth.username);
const canDelete = computed(() => isSuperuser.value && !isSelf.value);
// Only superusers may change other staff accounts (the server refuses with 403).
const canManage = computed(() => canManageUser(user.value));

const busy = reactive({
  profile: false,
  active: false,
  staff: false,
  password: false,
  grant: false,
  revoke: false,
  delete: false,
});

// --- Profile --------------------------------------------------------------
const PROFILE_FIELDS = ["username", "email", "first_name", "last_name"];
const profile = reactive({ username: "", email: "", first_name: "", last_name: "" });
const { errors: profileErrors, clear: clearProfileErrors, fail: failProfile } =
  useFormErrors(PROFILE_FIELDS);
const profileDirty = computed(
  () => !!user.value && PROFILE_FIELDS.some((f) => profile[f] !== (user.value[f] ?? "")),
);

const todayStr = todayUtc();
const grantForm = reactive({ plan: "pro", expires: "" });
const { errors: grantErrors, clear: clearGrantErrors, fail: failGrant } =
  useFormErrors(["plan", "expires_at"]);
const password = ref("");
const { errors: passwordErrors, clear: clearPasswordErrors, fail: failPassword } =
  useFormErrors(["password"]);

function syncProfile() {
  for (const f of PROFILE_FIELDS) profile[f] = user.value?.[f] ?? "";
}
/** Apply a fresh server copy of the user. */
function applyUser(fresh) {
  const wasSelf = isSelf.value;
  user.value = fresh;
  syncProfile();
  // Editing yourself: keep the stored session profile in step.
  if (wasSelf) setUser(fresh);
}

watch(user, (u, old) => {
  if (u && (!old || u.id !== old.id)) syncProfile();
});

// --- Audit entries --------------------------------------------------------
const audit = reactive({ items: [], loading: true, error: false });
let auditRequest = 0;
async function loadAudit() {
  if (!user.value) return;
  const req = ++auditRequest;
  audit.loading = true;
  audit.error = false;
  try {
    const res = await adminApi.auditLog.list({ search: user.value.username, page_size: 10 });
    if (req === auditRequest) audit.items = res.results ?? res;
  } catch {
    if (req === auditRequest) audit.error = true;
  } finally {
    if (req === auditRequest) audit.loading = false;
  }
}
watch(
  () => user.value?.id,
  (id) => {
    if (id) loadAudit();
  },
);

// Navigating from one user to another reuses this component.
watch(
  () => props.id,
  () => {
    user.value = null;
    load();
  },
);

// --- Actions --------------------------------------------------------------
/** Run a request with its in-flight flag and toasts. Resolves to { ok, result }. */
async function run(key, task, { success, fallback, onError }) {
  if (busy[key]) return { ok: false };
  busy[key] = true;
  try {
    const result = await task();
    if (success) toast.success(success);
    return { ok: true, result };
  } catch (err) {
    if (onError) onError(err, fallback);
    else toast.error(errorMessage(err, fallback));
    return { ok: false };
  } finally {
    busy[key] = false;
  }
}

async function saveProfile() {
  clearProfileErrors();
  const body = Object.fromEntries(PROFILE_FIELDS.map((f) => [f, profile[f]]));
  const { ok, result } = await run("profile", () => adminApi.users.update(user.value.id, body), {
    success: "Profile saved.",
    fallback: "Could not save the profile.",
    onError: failProfile,
  });
  if (ok) {
    applyUser(result);
    loadAudit();
  }
}

async function patchFlag(key, field, value, success) {
  const { ok, result } = await run(key, () => adminApi.users.update(user.value.id, { [field]: value }), {
    success,
    fallback: "Could not update the user.",
  });
  if (ok) {
    // Keep unsaved profile edits; only the flags change.
    const edits = { ...profile };
    applyUser(result);
    Object.assign(profile, edits);
    loadAudit();
  }
}

async function setActive(value) {
  if (!value) {
    const ok = await confirm({
      title: "Deactivate this user?",
      message: `${user.value.username} will no longer be able to sign in.`,
      confirmLabel: "Deactivate",
    });
    if (!ok) return;
  }
  await patchFlag("active", "is_active", value, value ? "User activated." : "User deactivated.");
}

async function setStaff(value) {
  if (value) {
    const ok = await confirm({
      title: "Grant staff access?",
      message: `${user.value.username} will be able to open the admin panel and manage users.`,
      confirmLabel: "Grant staff access",
      danger: false,
    });
    if (!ok) return;
  }
  await patchFlag("staff", "is_staff", value, value ? "Staff access granted." : "Staff access removed.");
}

async function savePassword() {
  clearPasswordErrors();
  const { ok } = await run("password", () => adminApi.users.setPassword(user.value.id, password.value), {
    success: "Password updated.",
    fallback: "Could not set the password.",
    onError: failPassword,
  });
  if (ok) {
    password.value = "";
    loadAudit();
  }
}

async function grant(force = false) {
  clearGrantErrors();
  let needsForce = false;
  const { ok } = await run(
    "grant",
    () =>
      adminApi.users.grantSubscription(
        user.value.id,
        grantForm.plan,
        fromDateInput(grantForm.expires),
        force,
      ),
    {
      success: "Subscription granted.",
      fallback: "Could not grant the subscription.",
      onError: (err, fallback) => {
        // A live PayPal subscription needs an explicit confirmation to replace.
        if (err?.response?.status === 400 && err.response.data?.code === "paypal_subscription_active") {
          needsForce = true;
        } else {
          failGrant(err, fallback);
        }
      },
    },
  );
  if (needsForce) {
    const replace = await confirm({
      title: "Replace PayPal subscription?",
      message: "This user has an active PayPal subscription. Replace it and cancel it in PayPal?",
      confirmLabel: "Replace and cancel",
      danger: true,
    });
    if (replace) await grant(true);
    return;
  }
  if (ok) {
    grantForm.expires = "";
    // The response shape isn't guaranteed to be the user, so reload it.
    await load({ silent: true });
    loadAudit();
  }
}

async function revoke() {
  const ok = await confirm({
    title: "Revoke subscription?",
    message: `${user.value.username} will lose the ${sub.value?.plan || ""} plan right away.`,
    confirmLabel: "Revoke",
  });
  if (!ok) return;
  const { ok: done } = await run("revoke", () => adminApi.users.revokeSubscription(user.value.id), {
    success: "Subscription revoked.",
    fallback: "Could not revoke the subscription.",
  });
  if (done) {
    await load({ silent: true });
    loadAudit();
  }
}

async function removeUser() {
  const ok = await confirm({
    title: "Delete this user?",
    message: `This permanently deletes ${user.value.username} and their subscription. This cannot be undone.`,
    confirmLabel: "Delete user",
  });
  if (!ok) return;
  const { ok: done } = await run("delete", () => adminApi.users.remove(user.value.id), {
    success: "User deleted.",
    fallback: "Could not delete the user.",
  });
  if (done) router.replace("/admin/users");
}
</script>
