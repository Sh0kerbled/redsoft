<template>
  <div>
    <PageHeader title="Site content" subtitle="Replace the pictures shown on the public site and manage the Features carousel." />

    <!-- Single images -->
    <section class="mb-10" aria-labelledby="images-heading">
      <h2 id="images-heading" class="text-white text-[20px] font-bold mb-4">Images</h2>
      <ErrorState v-if="imagesError" :message="imagesError" :forbidden="imagesForbidden" @retry="loadImages" />
      <div v-else-if="imagesLoading && !images" class="grid gap-6 lg:grid-cols-2">
        <div v-for="n in 2" :key="n" class="adm-card p-5">
          <div class="adm-skeleton h-5 w-1/3 mb-4"></div>
          <div class="adm-skeleton aspect-video w-full"></div>
        </div>
      </div>
      <div v-else class="grid gap-6 lg:grid-cols-2">
        <ImageSlotCard
          v-for="img in images.images"
          :key="img.slot"
          :image="img"
          :default-src="DEFAULT_IMAGES[img.slot]"
          :hint="SLOT_META[img.slot]?.hint"
          :aspect-ratio="SLOT_META[img.slot]?.ratio"
          :max-bytes="images.max_bytes"
          @changed="onImageChanged"
        />
      </div>
    </section>

    <!-- Features carousel -->
    <section aria-labelledby="slides-heading">
      <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 id="slides-heading" class="text-white text-[20px] font-bold">Features carousel</h2>
          <p class="text-[#9d9d9d] text-[13px] mt-1">
            With no active slides, the site shows its three built-in slides.
          </p>
        </div>
        <button class="adm-btn adm-btn-primary" @click="openCreate">
          <Plus class="w-4 h-4" /> Add slide
        </button>
      </div>

      <div class="adm-card">
        <ErrorState v-if="slidesError" :message="slidesError" :forbidden="slidesForbidden" @retry="loadSlides" />
        <div v-else-if="slidesLoading && !slides" class="p-4 flex flex-col gap-3">
          <div v-for="n in 3" :key="n" class="adm-skeleton h-[72px] w-full"></div>
        </div>
        <EmptyState
          v-else-if="!slides.length"
          :icon="Images"
          title="No custom slides"
          message="The site is showing its built-in slides. Add a slide to replace them."
        />
        <ul v-else class="m-0 p-0 list-none divide-y divide-[#1f1e1e]">
          <li
            v-for="(s, index) in slides"
            :key="s.id"
            class="flex flex-wrap items-center gap-4 p-4"
            :class="{ 'opacity-60': busy.has(s.id) }"
          >
            <div class="w-[120px] shrink-0 aspect-[736/421] overflow-hidden rounded-[8px] border border-[#2c2c2c] bg-black">
              <img :src="mediaUrl(s.image_url)" :alt="`Slide ${index + 1}: ${s.title_en}`" class="size-full object-cover" loading="lazy" />
            </div>

            <div class="min-w-0 flex-1 basis-[200px]">
              <p class="text-white font-semibold truncate">{{ s.title_en }}</p>
              <p class="text-[#9d9d9d] text-[13px] truncate">{{ s.description_en }}</p>
              <p class="mt-1 flex gap-1.5 text-[11px] font-semibold uppercase tracking-wide">
                <span v-for="l in LANG_CODES" :key="l" :class="filled(s, l) ? 'text-emerald-400' : 'text-[#5a5a5a]'"
                  :title="filled(s, l) ? `${l.toUpperCase()} text set` : `${l.toUpperCase()} missing: English is used`">
                  {{ l }}
                </span>
              </p>
            </div>

            <div class="flex items-center gap-2" :title="s.is_active ? 'Visible on the site' : 'Hidden from the site'">
              <Toggle
                :model-value="s.is_active"
                :disabled="busy.has(s.id)"
                :aria-label="`Active: ${s.title_en}`"
                @update:model-value="setActive(s, $event)"
              />
              <span class="text-[13px] text-[#9d9d9d] w-[44px]">{{ s.is_active ? "Active" : "Hidden" }}</span>
            </div>

            <div class="flex items-center gap-2 ml-auto">
              <button
                class="adm-btn adm-btn-ghost adm-btn-sm !px-2"
                :disabled="index === 0 || reordering"
                :aria-label="`Move ${s.title_en} up`"
                @click="move(index, -1)"
              >
                <ArrowUp class="w-4 h-4" />
              </button>
              <button
                class="adm-btn adm-btn-ghost adm-btn-sm !px-2"
                :disabled="index === slides.length - 1 || reordering"
                :aria-label="`Move ${s.title_en} down`"
                @click="move(index, 1)"
              >
                <ArrowDown class="w-4 h-4" />
              </button>
              <button class="adm-btn adm-btn-ghost adm-btn-sm" :disabled="busy.has(s.id)" @click="openEdit(s)">
                <Pencil class="w-4 h-4" /> Edit
              </button>
              <button
                class="adm-btn adm-btn-danger adm-btn-sm !px-2"
                :disabled="busy.has(s.id)"
                :aria-label="`Delete ${s.title_en}`"
                @click="remove(s)"
              >
                <Trash2 class="w-4 h-4" />
              </button>
            </div>
          </li>
        </ul>
      </div>
    </section>

    <SlideFormModal
      :open="formOpen"
      :slide="editing"
      :max-bytes="images?.max_bytes || 0"
      @close="formOpen = false"
      @saved="onSaved"
    />
  </div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { ArrowDown, ArrowUp, Images, Pencil, Plus, Trash2 } from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import { errorMessage } from "@/api/client";
import { DEFAULT_IMAGES, loadSiteContent, mediaUrl } from "@/siteContent";
import EmptyState from "@/components/admin/EmptyState.vue";
import ErrorState from "@/components/admin/ErrorState.vue";
import ImageSlotCard from "@/components/admin/ImageSlotCard.vue";
import PageHeader from "@/components/admin/PageHeader.vue";
import SlideFormModal from "@/components/admin/SlideFormModal.vue";
import Toggle from "@/components/admin/Toggle.vue";
import { confirm } from "@/components/admin/confirm";
import { toast } from "@/components/admin/toast";
import { useResource } from "@/components/admin/useResource";

const SLOT_META = {
  hero: { hint: "Dashboard preview at the top of the home page. Best at 16:9, e.g. 1920x1080.", ratio: "1080 / 608" },
  overview_poster: { hint: "Poster of the overview video. Best at about 2:1, e.g. 1744x884.", ratio: "872 / 442" },
};
const LANG_CODES = ["en", "ru", "zh"];
const filled = (s, l) => !!(s[`title_${l}`] && s[`description_${l}`]);

// Keep the public site's cached content in step with what the admin just did.
const refreshSite = () => loadSiteContent({ force: true });

// --- Images ---------------------------------------------------------------
const {
  data: images,
  loading: imagesLoading,
  error: imagesError,
  forbidden: imagesForbidden,
  load: loadImages,
} = useResource(adminApi.content.images);

function onImageChanged(updated) {
  const i = images.value.images.findIndex((x) => x.slot === updated.slot);
  if (i !== -1) images.value.images[i] = updated;
  refreshSite();
}

// --- Slides ---------------------------------------------------------------
const {
  data: slides,
  loading: slidesLoading,
  error: slidesError,
  forbidden: slidesForbidden,
  load: loadSlides,
} = useResource(adminApi.content.slides.list);

const busy = reactive(new Set()); // slide ids with a request in flight
const reordering = ref(false);

const formOpen = ref(false);
const editing = ref(null);
const openCreate = () => {
  editing.value = null;
  formOpen.value = true;
};
const openEdit = (s) => {
  editing.value = s;
  formOpen.value = true;
};

async function onSaved() {
  formOpen.value = false;
  await loadSlides({ silent: true });
  refreshSite();
}

async function setActive(slide, value) {
  busy.add(slide.id);
  try {
    Object.assign(slide, await adminApi.content.slides.setActive(slide.id, value));
    refreshSite();
  } catch (err) {
    toast.error(errorMessage(err, "Could not update the slide."));
  } finally {
    busy.delete(slide.id);
  }
}

async function move(index, delta) {
  const list = slides.value;
  const target = index + delta;
  if (target < 0 || target >= list.length || reordering.value) return;
  const previous = [...list];
  const next = [...list];
  [next[index], next[target]] = [next[target], next[index]];
  slides.value = next; // optimistic
  reordering.value = true;
  try {
    slides.value = await adminApi.content.slides.reorder(next.map((s) => s.id));
    refreshSite();
  } catch (err) {
    slides.value = previous;
    toast.error(errorMessage(err, "Could not reorder the slides."));
    // A stale list (someone else changed the slides): show the current one.
    if (err?.response?.data?.code === "stale_order") loadSlides({ silent: true });
  } finally {
    reordering.value = false;
  }
}

async function remove(slide) {
  const ok = await confirm({
    title: "Delete slide?",
    message: `"${slide.title_en}" and its image will be deleted. This cannot be undone.`,
    confirmLabel: "Delete",
  });
  if (!ok) return;
  busy.add(slide.id);
  try {
    await adminApi.content.slides.remove(slide.id);
    toast.success("Slide deleted.");
    await loadSlides({ silent: true });
    refreshSite();
  } catch (err) {
    toast.error(errorMessage(err, "Could not delete the slide."));
  } finally {
    busy.delete(slide.id);
  }
}
</script>
