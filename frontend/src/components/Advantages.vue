<template>
  <section id="advantages" class="relative py-16 font-sans text-white md:py-24">
    <Container>
      <h2
        data-aos="fade-down"
        class="m-0 text-center text-2xl font-bold md:text-[32px] md:leading-[39px]"
      >
        {{ t("advantages.title") }}
      </h2>

      <div
        role="region"
        aria-roledescription="carousel"
        :aria-label="t('advantages.carouselLabel')"
        class="mt-8 md:mt-[60px]"
        @keydown.left="scrollByCard(-1)"
        @keydown.right="scrollByCard(1)"
      >
        <!-- Swipeable row on mobile/tablet, three-column grid from lg -->
        <div
          ref="scroller"
          class="-mx-6 flex snap-x snap-mandatory scroll-px-6 gap-4 overflow-x-auto px-6 md:-mx-10 md:scroll-px-10 md:gap-6 md:px-10 lg:mx-0 lg:grid lg:grid-cols-3 lg:overflow-visible lg:px-0 xl:gap-10 [&::-webkit-scrollbar]:hidden [scrollbar-width:none]"
          @scroll.passive="updateEdges"
        >
          <article
            v-for="(item, index) in items"
            :key="item.key"
            data-aos="fade-up"
            :data-aos-delay="index * 120"
            class="relative isolate flex w-full shrink-0 snap-start flex-col items-start gap-6 overflow-hidden rounded-[20px] bg-[linear-gradient(180deg,rgba(196,42,23,0.32)_0%,rgba(255,255,255,0.0032)_100%)] p-7 pb-8 md:w-[320px] lg:min-h-[447px] lg:w-auto"
          >
            <div
              aria-hidden="true"
              class="pointer-events-none absolute -bottom-6 -left-6 -z-10 h-[172px] w-[172px] rounded-full bg-primary blur-[100px]"
            ></div>
            <div
              aria-hidden="true"
              class="pointer-events-none absolute -right-[50px] -top-[50px] -z-10 h-[212px] w-[212px] rounded-full bg-primary blur-[60px]"
            ></div>

            <div
              aria-hidden="true"
              class="pointer-events-none absolute -right-11 flex h-[200px] w-[200px] items-center justify-center opacity-30"
              :class="item.shapeWrapClass"
            >
              <component :is="item.shape" class="text-primary-30" :class="item.glyphClass" />
            </div>

            <div
              aria-hidden="true"
              class="relative flex h-[84px] w-[84px] shrink-0 items-center justify-center rounded-[20px] bg-[linear-gradient(180deg,#C42A17_0%,#8B0000_100%)]"
            >
              <div class="flex h-[52px] w-[52px] items-center justify-center">
                <component :is="item.icon" class="text-primary-20" :class="item.glyphClass" />
              </div>
            </div>

            <div class="relative flex flex-col gap-4">
              <h3 class="m-0 text-2xl font-semibold leading-8 md:text-[29px] md:leading-[35px]">
                {{ t(`advantages.${item.key}.title`) }}
              </h3>
              <p class="m-0 text-base leading-6 text-ink-10 md:text-xl md:leading-7">
                {{ t(`advantages.${item.key}.text`) }}
              </p>
            </div>
          </article>
        </div>

        <div class="mt-6 flex items-center justify-center gap-6 lg:hidden">
          <CarouselButton
            direction="prev"
            :label="t('advantages.prev')"
            :disabled="atStart"
            @click="scrollByCard(-1)"
          />
          <CarouselButton
            direction="next"
            :label="t('advantages.next')"
            :disabled="atEnd"
            @click="scrollByCard(1)"
          />
        </div>
      </div>
    </Container>
  </section>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import Container from "@/components/ui/Container.vue";
import CarouselButton from "@/components/ui/CarouselButton.vue";
import Shield from "@/assets/Shield.vue";
import Time from "@/assets/Time.vue";
import Price from "@/assets/Price.vue";
import ShapeShield from "@/assets/ShapeShield.vue";
import ShapeTime from "@/assets/ShapeTime.vue";
import ShapePrice from "@/assets/ShapePrice.vue";

const { t } = useI18n();

const items = [
  {
    key: "protection",
    icon: Shield,
    shape: ShapeShield,
    glyphClass: "h-[74.36%] w-[66.6%]",
    shapeWrapClass: "-top-11",
  },
  {
    key: "time",
    icon: Time,
    shape: ShapeTime,
    glyphClass: "h-[75%] w-[75%]",
    shapeWrapClass: "-top-11",
  },
  {
    key: "price",
    icon: Price,
    shape: ShapePrice,
    glyphClass: "h-[58.34%] w-[75%]",
    shapeWrapClass: "-top-[50px]",
  },
];

// Carousel state below lg: the row scrolls natively (swipe, snap); the chevrons scroll by one card.
const scroller = ref(null);
const atStart = ref(true);
const atEnd = ref(false);

const updateEdges = () => {
  const el = scroller.value;
  if (!el) return;
  atStart.value = el.scrollLeft <= 1;
  atEnd.value = el.scrollLeft + el.clientWidth >= el.scrollWidth - 1;
};

const scrollByCard = (dir) => {
  const el = scroller.value;
  if (!el || !el.firstElementChild) return;
  const gap = parseFloat(getComputedStyle(el).columnGap) || 0;
  const step = el.firstElementChild.getBoundingClientRect().width + gap;
  el.scrollBy({ left: dir * step, behavior: "smooth" });
};

onMounted(updateEdges);
</script>
