<template>
  <section class="relative font-sans text-white">
    <!-- Decorative glows (Figma "Ellipse 151/152"), positioned on a 402px (mobile) / 1200px (desktop) frame -->
    <div
      aria-hidden="true"
      class="pointer-events-none absolute inset-y-0 left-1/2 -z-10 w-[402px] -translate-x-1/2 md:w-[1200px]"
    >
      <div
        class="absolute bottom-0 right-[26px] h-[367px] w-[352px] rounded-full bg-[linear-gradient(180deg,#4C001C_0%,#0B004C_22.12%,#1B00B2_100%)] blur-[140px] md:right-[179px] md:h-[877px] md:w-[843px] md:blur-[600px]"
      ></div>
      <div
        class="absolute left-[95px] top-[367px] h-[163px] w-[210px] rounded-full bg-[linear-gradient(180deg,#FF001C_0%,#3B2E86_70.67%,#0E0B20_100%)] blur-[40px] md:left-[350px] md:top-[329px] md:h-[387px] md:w-[500px] md:blur-[125px]"
      ></div>
    </div>

    <div class="relative z-10 mx-auto flex w-full max-w-site flex-col items-center">
      <div
        class="flex w-full flex-col items-center px-6 pt-[100px] text-center md:pt-[52px]"
      >
        <div
          class="flex w-full flex-col items-center gap-3 md:gap-5 animate-fade-down animate-once animate-duration-[800ms]"
        >
          <h1
            class="m-0 w-full text-[40px] font-bold leading-[normal] md:text-[52px]"
          >
            <span class="block">{{ t("hero.titleLine1") }}</span>
            <span class="block text-gradient-brand">{{ t("hero.titleLine2") }}</span>
          </h1>
          <p
            class="m-0 max-w-[354px] text-base font-medium leading-6 md:max-w-[675px] md:text-xl"
          >
            {{ t("hero.text") }}
          </p>
        </div>

        <div class="mt-6 md:p-1">
          <Button
            glow
            class="px-6 py-3 text-xs font-bold md:px-10 md:py-4 md:text-xl"
          >
            {{ t("hero.download") }}
          </Button>
        </div>
      </div>

      <!-- Dashboard preview. Padded 160px beyond the frame so its glow shadow isn't cut by the fade mask -->
      <div
        class="pointer-events-none -mt-[143px] mb-[52px] w-[calc(100%+320px)] max-w-none px-[176px] pt-[160px] [mask-image:linear-gradient(#000,#000),linear-gradient(180deg,#000_3%,transparent_92%)] [mask-position:0_0,0_100%] [mask-repeat:no-repeat] [mask-size:100%_160px,100%_calc(100%-160px)] md:-mt-[124px] md:mb-[54px] md:[mask-image:linear-gradient(#000,#000),linear-gradient(180deg,#000_18%,transparent_86%)]"
      >
        <div
          class="relative mx-auto aspect-[370/216] w-full max-w-[1112px] rounded-[12px] border-[0.33px] border-ink-90 bg-black shadow-hero-frame-sm animate-fade-up animate-once animate-duration-[800ms] md:aspect-[1112/598] md:rounded-frame md:border md:shadow-hero-frame"
        >
          <img
            :src="imageSrc('hero')"
            :alt="t('hero.imageAlt')"
            width="1920"
            height="1080"
            fetchpriority="high"
            class="absolute left-[2.2%] top-[3.7%] aspect-[1080/608] w-[95.6%] object-cover md:left-[1.44%] md:top-[2.7%] md:w-[97.1%]"
          />
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import Button from "@/components/ui/Button.vue";
import { useSiteContent } from "@/siteContent";

const { t } = useI18n();
const { imageSrc } = useSiteContent();
</script>
