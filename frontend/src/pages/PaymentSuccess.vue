<template>
  <div class="flex min-h-screen flex-col bg-black font-sans text-white">
    <Navbar class="sticky top-0 z-50" />

    <main class="flex flex-1 flex-col items-center justify-center px-4 py-16">
      <div class="flex flex-col items-center gap-6 text-center">
        <div
          class="flex size-[72px] items-center justify-center rounded-full bg-primary shadow-[0_0_20px_4px_#3e1112]"
        >
          <Check class="size-9 text-white" aria-hidden="true" />
        </div>
        <h1 class="m-0 text-2xl font-bold text-white sm:text-[32px]">
          {{ t("payment.successTitle") }}
        </h1>
        <p class="m-0 max-w-[400px] text-base text-ink-30 sm:text-lg">
          {{ t("payment.successText") }}
        </p>
        <Button to="/" glow class="mt-4 px-12 py-3 text-lg font-semibold">
          {{ t("payment.successButton") }}
        </Button>
      </div>
    </main>

    <Footer />
  </div>
</template>

<script setup>
import { onMounted } from "vue";
import { useRoute } from "vue-router";
import { useI18n } from "vue-i18n";
import { Check } from "lucide-vue-next";
import api, { errorMessage } from "@/api/client";
import Navbar from "@/components/Navbar.vue";
import Footer from "@/components/Footer.vue";
import Button from "@/components/ui/Button.vue";

const { t } = useI18n();
const route = useRoute();

onMounted(async () => {
  const subscriptionId = route.query.subscription_id;
  if (!subscriptionId) return;

  try {
    // The backend derives the plan from PayPal, not from the URL.
    await api.post("/payments/activate-subscription/", {
      subscription_id: subscriptionId,
    });
  } catch (err) {
    // Don't log the raw error: it embeds the request config incl. the Authorization header.
    console.error("Activation error:", err.response?.status, errorMessage(err));
  }
});
</script>
