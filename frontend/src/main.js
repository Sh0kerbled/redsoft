import { createApp } from "vue";
import App from "./App.vue";
import "./main.css";
import AOS from "aos";
import "aos/dist/aos.css";
import router from "./router";
import i18n from "./i18n";
import { refreshProfileOnce } from "./profile";

// Re-sync is_staff / is_superuser with the server (non-blocking; the router
// guard awaits it before entering /admin).
refreshProfileOnce();

const app = createApp(App);

app.use(i18n);
app.use(router);
app.mount("#app");

router.isReady().then(() => {
  AOS.init({
    once: true,
    duration: 800,
    easing: "ease-out-cubic",
    offset: 120,
    disableMutationObserver: true,
  });
});

if ("scrollRestoration" in history) {
  history.scrollRestoration = "manual";
}
