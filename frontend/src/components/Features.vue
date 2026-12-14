<template>
  <section id="features" class="relative py-16 font-sans text-white md:py-24">
    <!-- Decorative glow behind the screenshots -->
    <div
      aria-hidden="true"
      class="pointer-events-none absolute -z-10 left-1/2 top-24 h-[240px] w-full max-w-[736px] -translate-x-1/2 rounded-full bg-[#560000] blur-[60px] md:h-[300px]"
    ></div>

    <div class="relative z-10">
      <h2
        data-aos="fade-up"
        class="m-0 text-center text-2xl font-bold md:text-[32px] md:leading-[39px]"
      >
        {{ t("features.title") }}
      </h2>

      <div
        role="region"
        aria-roledescription="carousel"
        :aria-label="t('features.carouselLabel')"
        data-aos="fade-up"
        data-aos-delay="150"
        class="mt-8 md:mt-16"
        @keydown.left="prev"
        @keydown.right="next"
      >
        <div class="relative mx-auto max-w-site px-6 md:px-0">
          <!-- Slides: one centered, the neighbours peek out from behind on md+ -->
          <div
            class="relative aspect-[736/421] touch-pan-y overflow-hidden md:aspect-[1200/421] md:overflow-visible"
            @touchstart.passive="onTouchStart"
            @touchend.passive="onTouchEnd"
          >
            <div
              v-for="(slide, index) in slides"
              :key="slide.id"
              role="group"
              aria-roledescription="slide"
              :aria-label="`${index + 1} / ${slides.length}`"
              :aria-hidden="index !== current ? 'true' : undefined"
              class="absolute top-1/2 aspect-[736/421] -translate-x-1/2 -translate-y-1/2 overflow-hidden rounded-xl bg-black transition-all duration-500 ease-in-out motion-reduce:transition-none md:rounded-[20px]"
              :class="slideClass(index)"
            >
              <img
                :src="slide.image"
                :alt="t('features.imageAlt', { title: slide.title })"
                width="1920"
                height="1080"
                loading="lazy"
                decoding="async"
                class="h-full w-full object-cover"
              />
              <div
                v-if="index !== current"
                aria-hidden="true"
                class="absolute inset-0 bg-black/30"
              ></div>
            </div>

            <!-- Fade of the screenshots into the description -->
            <div
              aria-hidden="true"
              class="pointer-events-none absolute inset-x-0 bottom-0 z-20 hidden h-[45%] bg-[linear-gradient(180deg,rgba(0,0,0,0)_0%,#000000_100%)] md:block"
            ></div>
          </div>

          <!-- Arrows (and scroll indicator on mobile); md:contents lets the buttons sit over the slides -->
          <div v-if="slides.length > 1" class="mt-6 flex items-center justify-center gap-6 md:contents">
            <CarouselButton
              direction="prev"
              :label="t('features.prev')"
              class="md:absolute md:left-[6.67%] md:top-[calc(50%_-_32px)] md:z-30"
              @click="prev"
            />

            <ol class="m-0 flex list-none items-center gap-2 p-0 md:hidden">
              <li v-for="(slide, index) in slides" :key="slide.id">
                <button
                  type="button"
                  :aria-label="t('features.goTo', { title: slide.title })"
                  :aria-current="index === current ? 'true' : undefined"
                  class="flex cursor-pointer items-center py-3"
                  @click="current = index"
                >
                  <span
                    class="block h-1 rounded-full transition-all duration-300"
                    :class="index === current ? 'w-10 bg-primary-50' : 'w-5 bg-ink-80'"
                  ></span>
                </button>
              </li>
            </ol>

            <CarouselButton
              direction="next"
              :label="t('features.next')"
              class="md:absolute md:right-[6.67%] md:top-[calc(50%_-_32px)] md:z-30"
              @click="next"
            />
          </div>
        </div>

        <!-- All descriptions share one grid cell so the height never jumps between slides -->
        <Container class="mt-4 md:mt-2">
          <div class="mx-auto grid max-w-[1040px]" aria-live="polite">
            <div
              v-for="(slide, index) in slides"
              :key="slide.id"
              class="col-start-1 row-start-1 flex flex-col gap-3 transition-opacity duration-300 motion-reduce:transition-none md:gap-4"
              :class="index === current ? 'opacity-100' : 'invisible opacity-0'"
              :aria-hidden="index !== current ? 'true' : undefined"
            >
              <h3 class="m-0 text-2xl font-semibold md:text-[32px] md:leading-[39px]">
                {{ slide.title }}
              </h3>
              <p class="m-0 text-base leading-6 text-ink-10 md:text-justify md:text-xl">
                {{ slide.description }}
              </p>
            </div>
          </div>
        </Container>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import Container from "@/components/ui/Container.vue";
import CarouselButton from "@/components/ui/CarouselButton.vue";
import { DEFAULT_SLIDES, mediaUrl, pickText, useSiteContent } from "@/siteContent";

const { t, locale } = useI18n();
const { loaded, slides: remoteSlides } = useSiteContent();

// Slides added in the admin panel win; with none, the bundled three (copy from
// the i18n files) are shown. Nothing renders until the content has loaded, so a
// bundled slide never flashes before the real ones replace it.
const slides = computed(() => {
  if (!loaded.value) return [];
  if (remoteSlides.value.length) {
    return remoteSlides.value.map((s) => ({
      id: `remote-${s.id}`,
      image: mediaUrl(s.image),
      title: pickText(s.title, locale.value),
      description: pickText(s.description, locale.value),
    }));
  }
  return DEFAULT_SLIDES.map((s) => ({
    id: s.id,
    image: s.image,
    title: t(`features.${s.id}.title`),
    description: t(`features.${s.id}.description`),
  }));
});

const current = ref(0);
// The slide list can shrink (content loaded, edited in the admin panel).
watch(slides, (list) => {
  if (current.value >= list.length) current.value = 0;
});

// The carousel loops: the neighbours shown behind the active slide wrap around too.
const next = () => {
  if (slides.value.length > 1) current.value = (current.value + 1) % slides.value.length;
};
const prev = () => {
  if (slides.value.length > 1)
    current.value = (current.value - 1 + slides.value.length) % slides.value.length;
};

// 0 = active, 1 = right neighbour, 2 = left neighbour. On mobile the neighbours wait off-screen.
// With two slides the only neighbour sits on the right; with one there is none.
const slideClass = (index) => {
  const offset = (index - current.value + slides.value.length) % slides.value.length;
  if (offset === 0)
    return "left-1/2 z-10 w-full opacity-100 shadow-hero-frame-sm md:w-[61.33%] md:shadow-hero-frame";
  if (offset === 1)
    return "left-[150%] z-0 w-full opacity-0 md:left-[68.33%] md:w-1/2 md:scale-90 md:opacity-80";
  return "left-[-50%] z-0 w-full opacity-0 md:left-[31.67%] md:w-1/2 md:scale-90 md:opacity-80";
};

let touchStartX = null;
const onTouchStart = (e) => {
  touchStartX = e.changedTouches[0].clientX;
};
const onTouchEnd = (e) => {
  if (touchStartX === null) return;
  const dx = e.changedTouches[0].clientX - touchStartX;
  touchStartX = null;
  if (Math.abs(dx) < 40) return;
  if (dx < 0) next();
  else prev();
};
</script>
