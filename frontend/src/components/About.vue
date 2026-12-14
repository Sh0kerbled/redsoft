<template>
  <section id="about" class="relative font-sans text-white">
    <div class="mx-auto max-w-site py-10 md:py-[52px]">
      <div class="relative">
        <!-- Red gradient + grid pattern; masked so it fades out into the page background above and below -->
        <div
          aria-hidden="true"
          class="pointer-events-none absolute inset-0 -z-10 bg-[linear-gradient(270deg,#190000_0.81%,rgba(0,0,0,0)_100%)] [mask-image:linear-gradient(180deg,transparent_0,#000_80px,#000_calc(100%-80px),transparent_100%)] md:[mask-image:linear-gradient(180deg,transparent_0,#000_140px,#000_calc(100%-140px),transparent_100%)]"
        >
          <img
            :src="pattern"
            alt=""
            width="1620"
            height="1200"
            loading="lazy"
            class="absolute inset-0 h-full w-full object-cover opacity-10"
          />
        </div>

        <div
          class="relative z-10 flex flex-col gap-10 px-6 py-10 md:px-10 md:py-11 wide:flex-row wide:items-center wide:justify-between wide:px-20"
        >
          <div
            data-aos="fade-right"
            class="flex max-w-[631px] flex-col gap-8 md:gap-[52px]"
          >
            <h2 class="m-0 text-2xl font-bold md:text-[28px] md:leading-[34px]">
              {{ t("about.title") }}
            </h2>

            <div class="flex flex-col gap-6 md:gap-8">
              <div class="flex flex-col gap-3 md:gap-4">
                <h3 class="m-0 text-xl font-semibold leading-7 md:text-2xl md:leading-8">
                  {{ t("about.automateTitle") }}
                </h3>
                <p id="about-anchor" class="m-0 text-base leading-6 text-ink-10 md:text-xl md:leading-7">
                  {{ t("about.automateText") }}
                </p>
              </div>

              <div class="flex flex-col gap-3 md:gap-4">
                <h3 class="m-0 text-xl font-semibold leading-7 md:text-2xl md:leading-8">
                  {{ t("about.whyTitle") }}
                </h3>
                <p class="m-0 text-base leading-6 text-ink-10 md:text-xl md:leading-7">
                  {{ t("about.whyText") }}
                </p>
              </div>
            </div>
          </div>

          <BigLogo
            data-aos="fade-left"
            data-aos-anchor="#about-anchor"
            aria-hidden="true"
            class="mx-auto h-[200px] w-[200px] shrink-0 md:h-[240px] md:w-[240px] wide:mx-0 wide:h-[285px] wide:w-[285px]"
          />
        </div>
      </div>
    </div>

    <!-- Fades into the neighbouring sections -->
  </section>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import BigLogo from "@/assets/BigLogo.vue";
import pattern from "@/assets/images/pattern.webp";

const { t } = useI18n();
</script>
