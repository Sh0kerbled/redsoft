import { createRouter, createWebHistory } from "vue-router";
import Home from "@/pages/Home.vue";
import AOS from "aos";
import { isLoggedIn, isStaff } from "@/auth";
import { refreshProfileOnce } from "@/profile";

// Home is the landing page and stays in the main bundle; every other page is
// split into its own chunk and loaded on navigation.
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "Home", component: Home },
    // Matching is case-insensitive, so /auth and /Auth both work.
    { path: "/auth", name: "Auth", component: () => import("@/pages/Auth.vue") },
    {
      path: "/payment/success",
      name: "PaymentSuccess",
      component: () => import("@/pages/PaymentSuccess.vue"),
    },
    {
      path: "/payment/cancel",
      name: "PaymentCancel",
      component: () => import("@/pages/PaymentCancel.vue"),
    },
    {
      // The whole admin panel: one lazy layout, one lazy chunk per page.
      // Access is also enforced by the backend; the guard below is UX only.
      path: "/admin",
      component: () => import("@/pages/admin/AdminLayout.vue"),
      meta: { requiresStaff: true },
      children: [
        {
          path: "",
          name: "AdminDashboard",
          component: () => import("@/pages/admin/Dashboard.vue"),
        },
        {
          path: "users",
          name: "AdminUsers",
          component: () => import("@/pages/admin/Users.vue"),
        },
        {
          path: "users/:id(\\d+)",
          name: "AdminUserDetail",
          component: () => import("@/pages/admin/UserDetail.vue"),
          props: true,
        },
        {
          path: "subscriptions",
          name: "AdminSubscriptions",
          component: () => import("@/pages/admin/Subscriptions.vue"),
        },
        {
          path: "content",
          name: "AdminContent",
          component: () => import("@/pages/admin/Content.vue"),
        },
        {
          path: "audit-log",
          name: "AdminAuditLog",
          component: () => import("@/pages/admin/AuditLog.vue"),
        },
        {
          path: "system",
          name: "AdminSystem",
          component: () => import("@/pages/admin/System.vue"),
        },
      ],
    },
    {
      path: "/:pathMatch(.*)*",
      name: "not-found",
      component: () => import("@/components/NotFound.vue"),
    },
  ],
  scrollBehavior(to) {
    if (to.hash) {
      return new Promise((resolve) => {
        setTimeout(() => {
          resolve({
            el: to.hash,
            behavior: "smooth",
            top: 100,
          });
        }, 300);
      });
    }
    return { top: 0 };
  },
});

router.beforeEach(async (to) => {
  if (!to.matched.some((r) => r.meta.requiresStaff)) return true;
  const toAuth = { path: "/auth", query: { next: to.fullPath } };
  if (!isLoggedIn.value) return toAuth;
  // Make sure the staff flag is fresh before deciding.
  await refreshProfileOnce();
  if (!isLoggedIn.value) return toAuth;
  return isStaff.value ? true : { path: "/" };
});

router.afterEach(() => {
  setTimeout(() => {
    AOS.refreshHard();
  }, 300);
});

export default router;
