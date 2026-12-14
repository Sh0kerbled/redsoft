<template>
  <div class="flex min-h-screen flex-col bg-black font-sans text-white">
    <Navbar class="sticky top-0 z-50" />

    <main class="flex flex-1 flex-col items-center justify-center px-4 py-16">
      <div class="flex flex-col items-center gap-6 text-center">
        <div
          class="flex size-[72px] items-center justify-center rounded-full bg-ink-90 shadow-[0_0_20px_4px_#222]"
        >
          <X class="size-9 text-white" aria-hidden="true" />
        </div>
        <h1 class="m-0 text-2xl font-bold text-white sm:text-[32px]">
          {{ t("payment.cancelTitle") }}
        </h1>
        <p class="m-0 max-w-[400px] text-base text-ink-30 sm:text-lg">
          {{ t("payment.cancelText") }}
        </p>
        <Button
          :to="{ path: '/', hash: '#pricing' }"
          glow
          class="mt-4 px-12 py-3 text-lg font-semibold"
        >
          {{ t("payment.cancelButton") }}
        </Button>
      </div>
    </main>

    <Footer />
  </div>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import { X } from "lucide-vue-next";
import Navbar from "@/components/Navbar.vue";
import Footer from "@/components/Footer.vue";
import Button from "@/components/ui/Button.vue";

const { t } = useI18n();
</script>
