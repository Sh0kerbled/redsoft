<template>
  <div class="relative isolate flex min-h-screen flex-col overflow-x-clip bg-black font-sans text-white">
    <Navbar class="sticky top-0 z-50" />

    <main
      class="relative flex min-h-[520px] flex-1 flex-col items-center justify-center px-4 py-16 text-center lg:min-h-[661px]"
    >
      <!-- Background glow: an elliptical orbit done in CSS, x and y a quarter period apart. -->
      <div class="pointer-events-none absolute left-1/2 top-11 -z-10 size-0" aria-hidden="true">
        <div class="orbit-x glow">
          <div class="orbit-y size-full rounded-full"></div>
        </div>
      </div>

      <h1
        class="relative z-10 m-0 bg-linear-to-b from-white to-ink-40 bg-clip-text text-[120px] font-extrabold leading-none text-transparent drop-shadow-[-24px_20px_52px_rgba(0,0,0,0.5)] sm:text-[200px] sm:leading-[242px]"
      >
        404
      </h1>

      <h2 class="relative z-10 m-0 mt-4 max-w-[559px] text-xl font-bold text-white sm:mt-0 sm:text-2xl">
        {{ t("notFound.title") }}
      </h2>

      <p class="relative z-10 m-0 mt-6 max-w-[559px] text-base text-white sm:mt-[23px] sm:text-xl">
        {{ t("notFound.text") }}
      </p>

      <Button to="/" glow class="relative z-10 mt-10 h-14 w-[175px] text-xl font-bold sm:mt-[38px]">
        {{ t("notFound.home") }}
      </Button>
    </main>

    <Footer />
  </div>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import Navbar from "@/components/Navbar.vue";
import Footer from "@/components/Footer.vue";
import Button from "@/components/ui/Button.vue";

const { t } = useI18n();
</script>

<style scoped>
.glow {
  --d: 560px;
  --ax: 120px;
  --ay: 90px;
  width: var(--d);
  height: var(--d);
  margin: calc(var(--d) / -2) 0 0 calc(var(--d) / -2);
}
@media (min-width: 640px) {
  .glow {
    --d: 1014px;
    --ax: 250px;
    --ay: 180px;
  }
}
.orbit-y {
  background: linear-gradient(180deg, #990000 19.38%, #1000c4 138.02%);
  filter: blur(100px);
}
/* 10 s per lap. */
.orbit-x {
  animation: orbit-x 5s ease-in-out infinite alternate;
  will-change: transform;
}
.orbit-y {
  animation: orbit-y 5s ease-in-out -2.5s infinite alternate;
  will-change: transform;
}
@keyframes orbit-x {
  from {
    transform: translateX(var(--ax));
  }
  to {
    transform: translateX(calc(var(--ax) * -1));
  }
}
@keyframes orbit-y {
  from {
    transform: translateY(calc(var(--ay) * -1));
  }
  to {
    transform: translateY(var(--ay));
  }
}
@media (prefers-reduced-motion: reduce) {
  .orbit-x,
  .orbit-y {
    animation: none;
  }
}
</style>
