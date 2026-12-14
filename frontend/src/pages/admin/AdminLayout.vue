<template>
  <div class="min-h-screen bg-black text-white flex">
    <!-- Mobile backdrop -->
    <transition
      enter-active-class="transition duration-150"
      enter-from-class="opacity-0"
      leave-active-class="transition duration-150"
      leave-to-class="opacity-0"
    >
      <div
        v-if="sidebarOpen"
        class="fixed inset-0 z-30 bg-black/70 lg:hidden"
        @click="sidebarOpen = false"
      ></div>
    </transition>

    <!-- Sidebar -->
    <aside
      class="fixed inset-y-0 left-0 z-40 w-[260px] bg-[#0b0b0b] border-r border-[#2c2c2c] flex flex-col transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:translate-x-0"
      :class="sidebarOpen ? 'translate-x-0' : '-translate-x-full'"
      aria-label="Admin navigation"
    >
      <div class="h-[72px] px-6 flex items-center justify-between border-b border-[#2c2c2c]">
        <RouterLink to="/admin" class="flex items-center gap-3">
          <span class="w-9 h-9 rounded-[10px] bg-[#8b0000] flex items-center justify-center shadow-[0_0_7px_1px_#3e1112]">
            <ShieldCheck class="w-5 h-5 text-white" />
          </span>
          <span class="flex flex-col leading-tight">
            <span class="font-bold text-[16px]">RedSoft</span>
            <span class="text-[11px] uppercase tracking-widest text-[#9d9d9d]">Admin</span>
          </span>
        </RouterLink>
        <button
          class="lg:hidden text-[#9d9d9d] hover:text-white"
          aria-label="Close menu"
          @click="sidebarOpen = false"
        >
          <X class="w-5 h-5" />
        </button>
      </div>

      <nav class="flex-1 overflow-y-auto p-4 flex flex-col gap-1">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 h-11 px-4 rounded-[12px] text-[15px] font-semibold transition-colors"
          :class="
            isActive(item)
              ? 'bg-[#8b0000] text-white shadow-[0_0_7px_1px_#3e1112]'
              : 'text-[#d9d9d9] hover:bg-[#1f1e1e] hover:text-white'
          "
          :aria-current="isActive(item) ? 'page' : undefined"
        >
          <component :is="item.icon" class="w-[18px] h-[18px] shrink-0" />
          {{ item.label }}
        </RouterLink>
      </nav>

      <div class="p-4 border-t border-[#2c2c2c]">
        <RouterLink
          to="/"
          class="flex items-center gap-3 h-11 px-4 rounded-[12px] text-[15px] text-[#9d9d9d] hover:bg-[#1f1e1e] hover:text-white transition-colors"
        >
          <ArrowLeft class="w-[18px] h-[18px]" />
          Back to site
        </RouterLink>
      </div>
    </aside>

    <!-- Content -->
    <div class="flex-1 min-w-0 flex flex-col">
      <header
        class="sticky top-0 z-20 h-[72px] px-4 sm:px-8 flex items-center justify-between gap-4 bg-black/90 backdrop-blur border-b border-[#2c2c2c]"
      >
        <button
          class="lg:hidden adm-btn adm-btn-ghost !px-0 w-10"
          aria-label="Open menu"
          @click="sidebarOpen = true"
        >
          <Menu class="w-5 h-5" />
        </button>
        <div class="hidden lg:block"></div>

        <div class="flex items-center gap-2 sm:gap-3 min-w-0">
          <RouterLink to="/" class="adm-btn adm-btn-ghost adm-btn-sm hidden sm:inline-flex">
            <ArrowLeft class="w-4 h-4" /> Back to site
          </RouterLink>
          <div class="flex items-center gap-3 px-3 h-10 rounded-[12px] bg-[#141414] border border-[#2c2c2c] min-w-0">
            <span class="w-7 h-7 rounded-full bg-[#8b0000] flex items-center justify-center text-[13px] font-bold shrink-0">
              {{ initial }}
            </span>
            <span class="text-[14px] font-semibold truncate max-w-[140px]">{{ auth.username || "Admin" }}</span>
            <span
              v-if="isSuperuser"
              class="hidden sm:inline text-[11px] uppercase tracking-wide text-[#ff8a8a]"
            >
              superuser
            </span>
          </div>
          <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="loggingOut" @click="logout">
            <LogOut class="w-4 h-4" />
            <span class="hidden sm:inline">Log out</span>
          </button>
        </div>
      </header>

      <main class="flex-1 p-4 sm:p-8 min-w-0">
        <RouterView />
      </main>
    </div>

    <ConfirmDialog />
    <ToastHost />
  </div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { RouterLink, RouterView, useRoute, useRouter } from "vue-router";
import {
  ArrowLeft,
  LayoutDashboard,
  LogOut,
  Menu,
  ScrollText,
  ShieldCheck,
  Server,
  Users,
  CreditCard,
  Images,
  X,
} from "lucide-vue-next";
import api from "@/api/client";
import { auth, clearAuth, isLoggedIn, isStaff, isSuperuser } from "@/auth";
import "@/components/admin/admin.css";
import ConfirmDialog from "@/components/admin/ConfirmDialog.vue";
import ToastHost from "@/components/admin/ToastHost.vue";

const route = useRoute();
const router = useRouter();

const nav = [
  { to: "/admin", label: "Dashboard", icon: LayoutDashboard, exact: true },
  { to: "/admin/users", label: "Users", icon: Users },
  { to: "/admin/subscriptions", label: "Subscriptions", icon: CreditCard },
  { to: "/admin/content", label: "Site content", icon: Images },
  { to: "/admin/audit-log", label: "Audit log", icon: ScrollText },
  { to: "/admin/system", label: "System", icon: Server },
];
const isActive = (item) =>
  item.exact ? route.path === item.to : route.path.startsWith(item.to);

const initial = computed(() => (auth.username || "A")[0].toUpperCase());

const sidebarOpen = ref(false);
watch(() => route.path, () => (sidebarOpen.value = false));

// The session can end while the panel is open (refresh token expired, logout
// in another tab, staff flag revoked): leave instead of showing a broken UI.
const loggingOut = ref(false);
watch(isLoggedIn, (loggedIn) => {
  if (!loggedIn && !loggingOut.value) {
    router.replace({ path: "/auth", query: { next: route.fullPath } });
  }
});
watch(isStaff, (staff) => {
  if (!staff && isLoggedIn.value) router.replace("/");
});

async function logout() {
  loggingOut.value = true;
  // Revoke the refresh token server-side; don't block the UI on it.
  if (auth.refresh) {
    api.post("/accounts/logout/", { refresh: auth.refresh }).catch(() => {});
  }
  clearAuth();
  await router.push("/auth");
}
</script>
