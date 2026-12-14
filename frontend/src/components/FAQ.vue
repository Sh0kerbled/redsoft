<template>
  <section id="faq" class="relative font-sans text-white">
    <!-- Decorative glows (Figma "Ellipse 159/160"); blur is baked into the SVGs -->
    <div aria-hidden="true" class="pointer-events-none absolute inset-0 -z-10">
      <img
        :src="glowLeft"
        alt=""
        class="absolute left-0 top-[180px] size-[1292px] max-w-none -translate-x-1/2 -translate-y-1/2 mix-blend-screen wide:left-[calc(50%-614px)] wide:top-[174px]"
      />
      <img
        :src="glowRight"
        alt=""
        class="absolute bottom-[184px] right-0 size-[1240px] max-w-none translate-x-1/2 translate-y-1/2 mix-blend-screen wide:left-[calc(50%+520px)] wide:right-auto wide:-translate-x-1/2"
      />
    </div>

    <Container class="relative z-10 py-16 md:py-24">
      <SectionTitle
        :title="t('faq.title')"
        :subtitle="t('faq.subtitle')"
        data-aos="fade-up"
        class="[&>h2]:leading-[normal] [&>p]:mt-3 [&>p]:max-w-[649px] [&>p]:font-normal [&>p]:leading-[normal] [&>p]:text-ink-30 md:[&>p]:mt-4"
      />

      <ul class="m-0 mx-auto mt-8 flex max-w-[960px] list-none flex-col gap-2 p-0 md:mt-16">
        <li
          v-for="(id, index) in ids"
          :key="id"
          data-aos="fade-up"
          :data-aos-delay="Math.min(index, 4) * 50"
        >
          <!-- Inner box carries the dynamic classes: Vue would wipe the AOS classes on a <li> that has :class -->
          <div
            class="rounded-[20px] border-2 transition-colors duration-300"
            :class="openId === id ? 'border-ink-50' : 'border-ink-80 hover:border-ink-60'"
          >
            <h3 class="m-0">
              <button
                :id="`faq-q-${id}`"
                type="button"
                class="flex w-full cursor-pointer items-center justify-between gap-4 rounded-[18px] p-4 text-left text-base font-normal leading-[normal] text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white md:p-6 md:text-xl"
                :aria-expanded="openId === id"
                :aria-controls="`faq-a-${id}`"
                @click="toggle(id)"
              >
                <span>{{ t(`faq.items.${id}.q`) }}</span>
                <IconPlus
                  class="size-6 shrink-0 transition-transform duration-300"
                  :class="openId === id && 'rotate-45'"
                />
              </button>
            </h3>
            <div
              :id="`faq-a-${id}`"
              role="region"
              :aria-labelledby="`faq-q-${id}`"
              :inert="openId !== id"
              class="grid transition-[grid-template-rows] duration-300 ease-in-out motion-reduce:transition-none"
              :class="openId === id ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]'"
            >
              <div class="overflow-hidden">
                <p class="m-0 px-4 pb-4 text-base leading-6 text-ink-30 md:px-6 md:pb-6 md:text-xl">
                  {{ t(`faq.items.${id}.a`) }}
                </p>
              </div>
            </div>
          </div>
        </li>
      </ul>
    </Container>
  </section>
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import Container from "@/components/ui/Container.vue";
import SectionTitle from "@/components/ui/SectionTitle.vue";
import IconPlus from "@/components/ui/icons/IconPlus.vue";
import glowLeft from "@/assets/images/faq-glow-left.svg";
import glowRight from "@/assets/images/faq-glow-right.svg";

const { t } = useI18n();

// Keys of faq.items.* in the locale files, in display order.
const ids = [
  "what",
  "accounts",
  "open",
  "ban",
  "credentials",
  "guard",
  "pro",
  "games",
  "advice",
];

// One answer open at a time; clicking the open one closes it.
const openId = ref(null);
const toggle = (id) => {
  openId.value = openId.value === id ? null : id;
};
</script>
