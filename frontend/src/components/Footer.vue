<template>
  <footer class="w-full border-t border-ink-80 font-sans">
    <Container class="py-[52px] md:py-24">
      <div
        class="flex flex-col gap-[52px] lg:flex-row lg:justify-between lg:p-[52px]"
      >
        <!-- Brand -->
        <div class="flex flex-col gap-6 lg:w-[383px] lg:shrink">
          <div class="flex items-center gap-3">
            <Logo class="size-14 shrink-0" />
            <span class="font-inter text-2xl font-semibold leading-[26px] text-white">
              REDSOFT
            </span>
          </div>
          <p
            class="m-0 font-inter text-base leading-[22px] text-ink-30 lg:text-xl lg:leading-[26px]"
          >
            {{ t("footer.description") }}
          </p>
        </div>

        <!-- Link columns -->
        <div class="flex gap-8 lg:gap-12 wide:gap-[120px]">
          <nav :aria-label="t('footer.product')" class="flex flex-col gap-8 lg:gap-[52px]">
            <h4 class="m-0 text-2xl font-semibold text-white">
              {{ t("footer.product") }}
            </h4>
            <ul class="m-0 flex list-none flex-col gap-4 p-0 lg:gap-6">
              <li v-for="id in productLinks" :key="id">
                <a
                  :href="`#${id}`"
                  class="text-base text-ink-30 transition-colors hover:text-white lg:text-xl"
                  @click.prevent="scrollToSection(id)"
                >
                  {{ t(`footer.productLinks.${id}`) }}
                </a>
              </li>
            </ul>
          </nav>

          <div class="flex flex-col gap-8 lg:gap-[52px]">
            <h4 class="m-0 text-2xl font-semibold text-white">
              {{ t("footer.legal") }}
            </h4>
            <!-- No legal pages exist yet, so these are plain text, not links. -->
            <ul class="m-0 flex list-none flex-col gap-4 p-0 lg:gap-6">
              <li
                v-for="key in legalLinks"
                :key="key"
                class="text-base text-ink-30 lg:text-xl"
              >
                {{ t(`footer.legalLinks.${key}`) }}
              </li>
            </ul>
          </div>
        </div>
      </div>
    </Container>
  </footer>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import Logo from "@/assets/logo.vue";
import Container from "@/components/ui/Container.vue";
import { scrollToSection } from "@/utils/scroll";

const { t } = useI18n();

// Keys double as the target section ids and as i18n keys (footer.productLinks.*).
const productLinks = ["about", "features", "advantages", "faq", "pricing"];
const legalLinks = ["terms", "privacy", "cookies", "refund"];
</script>
