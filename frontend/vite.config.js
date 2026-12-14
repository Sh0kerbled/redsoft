import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { fileURLToPath, URL } from "node:url";

// Inside docker compose the backend is reachable as http://backend:8000
// (set via API_PROXY_TARGET); outside Docker it is on localhost.
const apiTarget = process.env.API_PROXY_TARGET || "http://localhost:8000";
const proxy = { target: apiTarget, changeOrigin: true };

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    host: "0.0.0.0",
    proxy: {
      "/accounts": proxy,
      "/payments": proxy,
      // Admin panel API. Don't proxy /admin: that is a Vue route (Django's own
      // admin lives at /django-admin/).
      "/admin-api": proxy,
      // Public site content endpoint and the uploaded images it points to.
      "/content": proxy,
      "/media": proxy,
    },
  },
  build: {
    rollupOptions: {
      output: {
        // Keep framework code in a long-cacheable chunk separate from app code.
        manualChunks: {
          vendor: ["vue", "vue-router", "vue-i18n", "axios"],
        },
      },
    },
  },
});
