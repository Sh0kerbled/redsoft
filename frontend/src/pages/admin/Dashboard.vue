<template>
  <div>
    <PageHeader title="Dashboard" subtitle="Overview of users, subscriptions and recent activity.">
      <button class="adm-btn adm-btn-ghost" :disabled="loading" @click="load()">
        <RotateCw class="w-4 h-4" :class="{ 'animate-spin': loading }" /> Refresh
      </button>
    </PageHeader>

    <div v-if="error && !data" class="adm-card">
      <ErrorState :message="error" :forbidden="forbidden" @retry="load()" />
    </div>

    <template v-else>
      <div
        v-if="data && !data.payments_enabled"
        class="flex items-start gap-3 p-4 mb-6 rounded-[16px] border border-amber-900 bg-amber-950/30 text-amber-200"
        role="status"
      >
        <AlertTriangle class="w-5 h-5 shrink-0 mt-0.5 text-amber-400" />
        <p class="text-[14px] leading-5">
          Payments are disabled (PayPal is not configured). Users cannot subscribe themselves;
          subscriptions can only be granted manually from the user page.
        </p>
      </div>

      <!-- KPIs -->
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <StatCard
          label="Total users"
          :icon="Users"
          :loading="loading && !data"
          :value="formatNumber(data?.users.total)"
          :hint="`${formatNumber(data?.users.active)} active, ${formatNumber(data?.users.staff)} staff`"
        />
        <StatCard
          label="New users (7 days)"
          :icon="UserPlus"
          :loading="loading && !data"
          :value="formatNumber(data?.users.new_7d)"
          :hint="`${formatNumber(data?.users.new_30d)} in the last 30 days`"
        />
        <StatCard
          label="Active subscriptions"
          :icon="CreditCard"
          accent
          :loading="loading && !data"
          :value="formatNumber(data?.subscriptions.active)"
          :hint="`${formatNumber(data?.subscriptions.cancelled)} cancelled, ${formatNumber(data?.subscriptions.expired)} expired`"
        />
        <StatCard
          label="MRR"
          :icon="DollarSign"
          accent
          :loading="loading && !data"
          :value="formatMoney(data?.mrr)"
          hint="Monthly recurring revenue"
        />
        <StatCard
          label="Pro plan"
          :icon="Zap"
          :loading="loading && !data"
          :value="formatNumber(data?.subscriptions.by_plan?.pro)"
          hint="Active subscribers"
        />
        <StatCard
          label="Ultimate plan"
          :icon="Crown"
          :loading="loading && !data"
          :value="formatNumber(data?.subscriptions.by_plan?.ultimate)"
          hint="Active subscribers"
        />
      </div>

      <!-- Charts -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-4 mt-4">
        <div class="adm-card p-5">
          <h2 class="text-white font-semibold text-[16px] mb-1">New users</h2>
          <p class="text-[#9d9d9d] text-[13px] mb-4">Daily signups, last 30 days</p>
          <div v-if="loading && !data" class="adm-skeleton h-[200px]"></div>
          <AreaChart
            v-else
            :points="data?.signups_daily || []"
            unit="signups"
            color="#e11d48"
            aria-label="Daily signups, last 30 days"
          />
        </div>
        <div class="adm-card p-5">
          <h2 class="text-white font-semibold text-[16px] mb-1">New subscriptions</h2>
          <p class="text-[#9d9d9d] text-[13px] mb-4">Daily subscriptions started, last 30 days</p>
          <div v-if="loading && !data" class="adm-skeleton h-[200px]"></div>
          <AreaChart
            v-else
            :points="data?.subscriptions_daily || []"
            unit="subscriptions"
            color="#a78bfa"
            aria-label="Daily new subscriptions, last 30 days"
          />
        </div>
      </div>

      <!-- Plan distribution -->
      <div class="adm-card p-5 mt-4">
        <h2 class="text-white font-semibold text-[16px] mb-1">Plan distribution</h2>
        <p class="text-[#9d9d9d] text-[13px] mb-4">All users by current plan</p>
        <div v-if="loading && !data" class="adm-skeleton h-4"></div>
        <template v-else-if="data">
          <div
            v-if="planTotal"
            class="flex h-4 rounded-full overflow-hidden bg-[#1f1e1e]"
            role="img"
            :aria-label="planLabel"
          >
            <div
              v-for="seg in planSegments"
              :key="seg.key"
              :class="seg.bar"
              :style="{ width: `${(seg.value / planTotal) * 100}%` }"
              :title="`${seg.label}: ${seg.value}`"
            ></div>
          </div>
          <p v-else class="text-[#7a7a7a] text-[14px]">No users yet.</p>
          <ul class="flex flex-wrap gap-x-6 gap-y-2 mt-4 text-[14px]">
            <li v-for="seg in planSegments" :key="seg.key" class="flex items-center gap-2 text-[#d9d9d9]">
              <span class="w-3 h-3 rounded-full" :class="seg.bar"></span>
              {{ seg.label }}
              <span class="text-white font-semibold">{{ formatNumber(seg.value) }}</span>
              <span v-if="planTotal" class="text-[#7a7a7a]">({{ Math.round((seg.value / planTotal) * 100) }}%)</span>
            </li>
          </ul>
        </template>
      </div>

      <!-- Recent -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-4 mt-4">
        <div class="adm-card overflow-hidden">
          <div class="flex items-center justify-between px-5 pt-5 pb-3">
            <h2 class="text-white font-semibold text-[16px]">Recent users</h2>
            <RouterLink to="/admin/users" class="text-[13px] text-[#9d9d9d] hover:text-white">View all</RouterLink>
          </div>
          <ul v-if="loading && !data" class="px-5 pb-5 flex flex-col gap-3">
            <li v-for="n in 5" :key="n" class="adm-skeleton h-10"></li>
          </ul>
          <EmptyState v-else-if="!data?.recent_users?.length" title="No users yet" :icon="Users" />
          <ul v-else class="pb-2">
            <li v-for="u in data.recent_users" :key="u.id">
              <RouterLink
                :to="`/admin/users/${u.id}`"
                class="flex items-center gap-3 px-5 py-3 hover:bg-[#181818] transition-colors"
              >
                <span class="w-9 h-9 rounded-full bg-[#1f1e1e] border border-[#434343] flex items-center justify-center text-[14px] font-bold shrink-0">
                  {{ (u.username || "?")[0].toUpperCase() }}
                </span>
                <span class="min-w-0 flex-1">
                  <span class="block text-white text-[14px] font-semibold truncate">{{ u.username }}</span>
                  <span class="block text-[#9d9d9d] text-[13px] truncate">{{ u.email }}</span>
                </span>
                <Badge :value="u.effective_plan || 'basic'" />
                <span class="hidden sm:block text-[12px] text-[#7a7a7a] w-[90px] text-right">{{ timeAgo(u.date_joined) }}</span>
              </RouterLink>
            </li>
          </ul>
        </div>

        <div class="adm-card overflow-hidden">
          <div class="flex items-center justify-between px-5 pt-5 pb-3">
            <h2 class="text-white font-semibold text-[16px]">Recent actions</h2>
            <RouterLink to="/admin/audit-log" class="text-[13px] text-[#9d9d9d] hover:text-white">View all</RouterLink>
          </div>
          <ul v-if="loading && !data" class="px-5 pb-5 flex flex-col gap-3">
            <li v-for="n in 5" :key="n" class="adm-skeleton h-10"></li>
          </ul>
          <EmptyState v-else-if="!data?.recent_actions?.length" title="No actions logged yet" :icon="ScrollText" />
          <ul v-else class="pb-2">
            <li
              v-for="a in data.recent_actions"
              :key="a.id"
              class="flex items-start gap-3 px-5 py-3 border-b border-[#1a1a1a] last:border-0"
            >
              <span class="w-2 h-2 rounded-full bg-[#8b0000] mt-2 shrink-0"></span>
              <span class="min-w-0 flex-1">
                <span class="block text-white text-[14px] font-semibold">{{ humanizeAction(a.action) }}</span>
                <span class="block text-[#9d9d9d] text-[13px] truncate">
                  by {{ a.actor?.username || "system" }}<template v-if="a.target_repr"> on {{ a.target_repr }}</template>
                </span>
              </span>
              <span class="text-[12px] text-[#7a7a7a] whitespace-nowrap">{{ timeAgo(a.created_at) }}</span>
            </li>
          </ul>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { RouterLink } from "vue-router";
import {
  AlertTriangle,
  CreditCard,
  Crown,
  DollarSign,
  RotateCw,
  ScrollText,
  UserPlus,
  Users,
  Zap,
} from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import AreaChart from "@/components/admin/AreaChart.vue";
import Badge from "@/components/admin/Badge.vue";
import EmptyState from "@/components/admin/EmptyState.vue";
import ErrorState from "@/components/admin/ErrorState.vue";
import PageHeader from "@/components/admin/PageHeader.vue";
import StatCard from "@/components/admin/StatCard.vue";
import { toast } from "@/components/admin/toast";
import { useResource } from "@/components/admin/useResource";
import {
  formatMoney,
  formatNumber,
  humanizeAction,
  timeAgo,
} from "@/components/admin/format";

const { data, loading, error, forbidden, load: loadStats } = useResource(adminApi.stats);

// A failed manual refresh keeps the old numbers on screen and says so.
async function load() {
  const hadData = !!data.value;
  await loadStats();
  if (hadData && error.value) toast.error(error.value);
}

// Users without an active subscription are on the free "basic" plan.
const planSegments = computed(() => {
  const s = data.value;
  if (!s) return [];
  const pro = s.subscriptions.by_plan?.pro || 0;
  const ultimate = s.subscriptions.by_plan?.ultimate || 0;
  const basic = Math.max(0, s.users.total - pro - ultimate);
  return [
    { key: "basic", label: "Basic (free)", value: basic, bar: "bg-[#434343]" },
    { key: "pro", label: "Pro", value: pro, bar: "bg-[#8b0000]" },
    { key: "ultimate", label: "Ultimate", value: ultimate, bar: "bg-[#8b5cf6]" },
  ];
});
const planTotal = computed(() => planSegments.value.reduce((n, s) => n + s.value, 0));
const planLabel = computed(() =>
  planSegments.value.map((s) => `${s.label}: ${s.value}`).join(", "),
);
</script>
