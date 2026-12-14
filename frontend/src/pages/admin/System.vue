<template>
  <div>
    <PageHeader title="System" subtitle="Runtime status of the backend.">
      <button class="adm-btn adm-btn-ghost" :disabled="loading" @click="refresh">
        <RotateCw class="w-4 h-4" :class="{ 'animate-spin': loading }" /> Refresh
      </button>
    </PageHeader>

    <div v-if="error && !data" class="adm-card">
      <ErrorState :message="error" :forbidden="forbidden" @retry="load()" />
    </div>

    <div v-else-if="loading && !data" class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
      <div v-for="n in 6" :key="n" class="adm-skeleton h-[120px] rounded-[16px]"></div>
    </div>

    <template v-else-if="data">
      <div
        v-if="data.debug"
        class="flex items-start gap-3 p-4 mb-6 rounded-[16px] border border-red-900 bg-red-950/30 text-red-200"
        role="alert"
      >
        <AlertTriangle class="w-5 h-5 shrink-0 mt-0.5 text-red-400" />
        <p class="text-[14px] leading-5">
          <strong>DEBUG mode is on.</strong> Never run production with DJANGO_DEBUG enabled: it exposes
          settings and stack traces and relaxes security checks.
        </p>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <div class="adm-card p-5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-[13px] font-semibold uppercase tracking-wide text-[#9d9d9d]">Database</span>
            <Database class="w-5 h-5 text-[#9d9d9d]" />
          </div>
          <span class="flex items-center gap-2 text-[22px] font-bold" :class="data.database?.ok ? 'text-emerald-400' : 'text-red-400'">
            <component :is="data.database?.ok ? CheckCircle2 : XCircle" class="w-6 h-6" />
            {{ data.database?.ok ? "Connected" : "Unreachable" }}
          </span>
          <span class="text-[13px] text-[#9d9d9d]">Engine: {{ data.database?.vendor || "unknown" }}</span>
        </div>

        <div class="adm-card p-5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-[13px] font-semibold uppercase tracking-wide text-[#9d9d9d]">Payments</span>
            <CreditCard class="w-5 h-5 text-[#9d9d9d]" />
          </div>
          <span class="flex items-center gap-2 text-[22px] font-bold" :class="data.payments_enabled ? 'text-emerald-400' : 'text-amber-400'">
            <component :is="data.payments_enabled ? CheckCircle2 : AlertTriangle" class="w-6 h-6" />
            {{ data.payments_enabled ? "Enabled" : "Disabled" }}
          </span>
          <span class="text-[13px] text-[#9d9d9d]">
            <template v-if="data.payments_enabled">PayPal mode: {{ data.paypal_mode || "unknown" }}</template>
            <template v-else>PayPal is not configured; subscriptions are manual only.</template>
          </span>
        </div>

        <div class="adm-card p-5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-[13px] font-semibold uppercase tracking-wide text-[#9d9d9d]">Debug mode</span>
            <Bug class="w-5 h-5 text-[#9d9d9d]" />
          </div>
          <span class="flex items-center gap-2 text-[22px] font-bold" :class="data.debug ? 'text-red-400' : 'text-emerald-400'">
            <component :is="data.debug ? AlertTriangle : CheckCircle2" class="w-6 h-6" />
            {{ data.debug ? "On" : "Off" }}
          </span>
          <span class="text-[13px] text-[#9d9d9d]">
            {{ data.debug ? "Not safe for production." : "Production-safe setting." }}
          </span>
        </div>

        <div class="adm-card p-5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-[13px] font-semibold uppercase tracking-wide text-[#9d9d9d]">Versions</span>
            <Cpu class="w-5 h-5 text-[#9d9d9d]" />
          </div>
          <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-[14px]">
            <dt class="text-[#9d9d9d]">Django</dt>
            <dd class="text-white font-semibold">{{ data.django_version }}</dd>
            <dt class="text-[#9d9d9d]">Python</dt>
            <dd class="text-white font-semibold">{{ data.python_version }}</dd>
          </dl>
        </div>

        <div class="adm-card p-5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-[13px] font-semibold uppercase tracking-wide text-[#9d9d9d]">Server time</span>
            <Clock class="w-5 h-5 text-[#9d9d9d]" />
          </div>
          <span class="text-[22px] font-bold text-white">{{ formatDateTime(data.server_time) }}</span>
          <span class="text-[13px] text-[#9d9d9d]">{{ data.server_time }}</span>
        </div>

        <div class="adm-card p-5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-[13px] font-semibold uppercase tracking-wide text-[#9d9d9d]">Records</span>
            <HardDrive class="w-5 h-5 text-[#9d9d9d]" />
          </div>
          <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-[14px]">
            <dt class="text-[#9d9d9d]">Users</dt>
            <dd class="text-white font-semibold">{{ formatNumber(data.counts?.users) }}</dd>
            <dt class="text-[#9d9d9d]">Subscriptions</dt>
            <dd class="text-white font-semibold">{{ formatNumber(data.counts?.subscriptions) }}</dd>
            <dt class="text-[#9d9d9d]">Audit entries</dt>
            <dd class="text-white font-semibold">{{ formatNumber(data.counts?.audit_entries) }}</dd>
          </dl>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import {
  AlertTriangle,
  Bug,
  CheckCircle2,
  Clock,
  Cpu,
  CreditCard,
  Database,
  HardDrive,
  RotateCw,
  XCircle,
} from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import ErrorState from "@/components/admin/ErrorState.vue";
import PageHeader from "@/components/admin/PageHeader.vue";
import { formatDateTime, formatNumber } from "@/components/admin/format";
import { toast } from "@/components/admin/toast";
import { useResource } from "@/components/admin/useResource";

const { data, loading, error, forbidden, load } = useResource(adminApi.system);

// A failed manual refresh keeps the last values on screen and says so.
async function refresh() {
  const hadData = !!data.value;
  await load();
  if (hadData && error.value) toast.error(error.value);
}
</script>
