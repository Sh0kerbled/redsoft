<template>
  <section id="overview" class="font-sans text-white">
    <Container class="py-16 md:py-24">
      <SectionTitle
        :title="t('overview.title')"
        :subtitle="t('overview.subtitle')"
        data-aos="fade-up"
        class="[&>h2]:leading-[normal] [&>p]:mt-3 [&>p]:max-w-[649px] [&>p]:font-normal [&>p]:leading-[normal] [&>p]:text-ink-30 md:[&>p]:mt-6"
      />

      <div
        ref="playerRef"
        role="group"
        :aria-label="t('overview.player')"
        data-aos="fade-up"
        data-aos-delay="100"
        class="relative mx-auto mt-8 aspect-[872/442] w-full max-w-[872px] overflow-hidden rounded-xl border border-ink-40 bg-black md:mt-16 md:rounded-[20px]"
      >
        <video
          ref="videoRef"
          :src="VIDEO_SRC || undefined"
          :poster="imageSrc('overview_poster')"
          preload="none"
          playsinline
          class="absolute inset-0 size-full cursor-pointer object-cover"
          @click="togglePlay"
          @play="playing = true"
          @pause="playing = false"
          @ended="playing = false"
          @loadedmetadata="duration = videoRef.duration || 0"
          @timeupdate="currentTime = videoRef.currentTime"
          @volumechange="muted = videoRef.muted"
          @error="failed = true"
        />

        <!-- Big play button over the poster -->
        <button
          v-if="!playing"
          type="button"
          :disabled="unavailable"
          :aria-label="t('overview.play')"
          class="absolute left-1/2 top-1/2 flex size-16 -translate-x-1/2 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full text-white transition-transform duration-300 hover:scale-110 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white disabled:cursor-not-allowed disabled:hover:scale-100 md:size-[100px]"
          @click="togglePlay"
        >
          <IconPlay class="size-full" />
        </button>

        <p
          v-if="unavailable"
          class="absolute inset-x-0 top-3 m-0 text-center text-xs text-white md:top-5 md:text-sm"
        >
          <span class="rounded-full bg-black/70 px-3 py-1">{{ t("overview.unavailable") }}</span>
        </p>

        <!-- Control bar -->
        <div class="absolute inset-x-3 bottom-3 flex items-center gap-2 md:inset-x-[31px] md:bottom-[21px]">
          <button
            type="button"
            :disabled="unavailable"
            :aria-label="playing ? t('overview.pause') : t('overview.play')"
            :class="barButton"
            class="rounded-full bg-black px-2 py-1.5 md:px-3 md:py-2"
            @click="togglePlay"
          >
            <component :is="playing ? IconPause : IconPlay" class="size-6" />
          </button>

          <div class="flex min-w-0 flex-1 items-center gap-3 rounded-[20px] bg-black py-1.5 pl-3 pr-2 md:gap-4 md:py-2 md:pl-4 md:pr-3">
            <div
              role="slider"
              tabindex="0"
              :aria-label="t('overview.seek')"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-valuenow="Math.round(progress)"
              :aria-disabled="unavailable"
              class="group relative h-2 min-w-0 flex-1 cursor-pointer rounded-[20px] bg-ink-70 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white"
              @click="seekFromPointer"
              @keydown.left.prevent="seekBy(-5)"
              @keydown.right.prevent="seekBy(5)"
            >
              <div class="h-full rounded-[20px] bg-white" :style="{ width: `${progress}%` }" />
            </div>

            <div class="flex shrink-0 items-center gap-3 md:gap-5">
              <button
                type="button"
                :disabled="unavailable"
                :aria-label="muted ? t('overview.unmute') : t('overview.mute')"
                :class="barButton"
                @click="toggleMute"
              >
                <component :is="muted ? IconVolumeOff : IconVolume" class="size-6" />
              </button>
              <button
                type="button"
                :disabled="unavailable"
                :aria-label="t('overview.speed', { rate: RATES[rateIndex] })"
                :title="`${RATES[rateIndex]}x`"
                :class="barButton"
                @click="cycleRate"
              >
                <IconSettings class="size-6" />
              </button>
              <button
                type="button"
                :aria-label="fullscreen ? t('overview.exitFullscreen') : t('overview.fullscreen')"
                :class="barButton"
                @click="toggleFullscreen"
              >
                <IconExpand class="size-6" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </Container>
  </section>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import { useI18n } from "vue-i18n";
import Container from "@/components/ui/Container.vue";
import SectionTitle from "@/components/ui/SectionTitle.vue";
import IconPlay from "@/components/ui/icons/IconPlay.vue";
import IconPause from "@/components/ui/icons/IconPause.vue";
import IconVolume from "@/components/ui/icons/IconVolume.vue";
import IconVolumeOff from "@/components/ui/icons/IconVolumeOff.vue";
import IconSettings from "@/components/ui/icons/IconSettings.vue";
import IconExpand from "@/components/ui/icons/IconExpand.vue";
import { useSiteContent } from "@/siteContent";

const { t } = useI18n();
const { imageSrc } = useSiteContent();

// Video source: set the URL here once it exists (still a placeholder).
// While empty, or if the file fails to load, the poster stays and the controls are disabled.
const VIDEO_SRC = "";

const RATES = [1, 1.25, 1.5, 2];

const barButton =
  "flex size-6 shrink-0 cursor-pointer items-center justify-center text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white disabled:cursor-not-allowed disabled:opacity-50 box-content";

const playerRef = ref(null);
const videoRef = ref(null);
const playing = ref(false);
const muted = ref(false);
const failed = ref(false);
const duration = ref(0);
const currentTime = ref(0);
const rateIndex = ref(0);
const fullscreen = ref(false);

const unavailable = computed(() => !VIDEO_SRC || failed.value);
const progress = computed(() =>
  duration.value ? Math.min(100, (currentTime.value / duration.value) * 100) : 0,
);

const togglePlay = async () => {
  const video = videoRef.value;
  if (!video || unavailable.value) return;
  if (video.paused) {
    try {
      await video.play();
    } catch {
      failed.value = true;
    }
  } else {
    video.pause();
  }
};

const toggleMute = () => {
  if (videoRef.value) videoRef.value.muted = !videoRef.value.muted;
};

const cycleRate = () => {
  rateIndex.value = (rateIndex.value + 1) % RATES.length;
  if (videoRef.value) videoRef.value.playbackRate = RATES[rateIndex.value];
};

const seekFromPointer = (e) => {
  const video = videoRef.value;
  if (!video || !duration.value) return;
  const rect = e.currentTarget.getBoundingClientRect();
  const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
  video.currentTime = ratio * duration.value;
};

const seekBy = (seconds) => {
  const video = videoRef.value;
  if (!video || !duration.value) return;
  video.currentTime = Math.min(duration.value, Math.max(0, video.currentTime + seconds));
};

const toggleFullscreen = () => {
  if (document.fullscreenElement) document.exitFullscreen?.();
  else playerRef.value?.requestFullscreen?.();
};

const onFullscreenChange = () => {
  fullscreen.value = document.fullscreenElement === playerRef.value;
};

onMounted(() => document.addEventListener("fullscreenchange", onFullscreenChange));
onBeforeUnmount(() => document.removeEventListener("fullscreenchange", onFullscreenChange));
</script>
