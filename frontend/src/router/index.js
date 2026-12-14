import { createRouter, createWebHistory } from "vue-router";
import Home from "@/pages/Home.vue";
import AOS from "aos";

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

router.afterEach(() => {
  setTimeout(() => {
    AOS.refreshHard();
  }, 300);
});

export default router;
