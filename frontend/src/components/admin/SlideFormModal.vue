<template>
  <Modal :open="open" :title="slide ? 'Edit slide' : 'Add slide'" width="640px" @close="$emit('close')">
    <form id="slide-form" class="flex flex-col gap-4" novalidate @submit.prevent="save">
      <Field label="Image" :error="errors.image" for-id="slide-image" :hint="imageHint">
        <div class="flex flex-col sm:flex-row gap-3 sm:items-center">
          <div class="w-full sm:w-[180px] shrink-0 aspect-[736/421] overflow-hidden rounded-[10px] border border-[#2c2c2c] bg-black">
            <img v-if="preview" :src="preview" alt="Slide preview" class="size-full object-cover" />
            <div v-else class="size-full flex items-center justify-center text-[12px] text-[#7a7a7a]">No image</div>
          </div>
          <div>
            <input id="slide-image" type="file" class="sr-only" :accept="ACCEPT" @change="onPick" />
            <label for="slide-image" class="adm-btn adm-btn-ghost">
              <Upload class="w-4 h-4" /> {{ preview ? "Choose another" : "Choose image" }}
            </label>
          </div>
        </div>
      </Field>

      <div>
        <div class="flex gap-1 border-b border-[#2c2c2c] mb-4" role="tablist" aria-label="Language">
          <button
            v-for="lang in LANGS"
            :id="`slide-tab-${lang.code}`"
            :key="lang.code"
            type="button"
            role="tab"
            :aria-selected="tab === lang.code"
            :aria-controls="`slide-panel-${lang.code}`"
            class="relative px-4 h-10 text-[14px] font-semibold border-b-2 -mb-px transition-colors"
            :class="tab === lang.code ? 'border-[#8b0000] text-white' : 'border-transparent text-[#9d9d9d] hover:text-white'"
            @click="tab = lang.code"
          >
            {{ lang.label }}
            <span v-if="hasError(lang.code)" class="absolute top-2 right-1 w-1.5 h-1.5 rounded-full bg-red-400" aria-label="has errors"></span>
          </button>
        </div>

        <!-- All panels stay mounted (v-show) so field errors in a hidden tab are not lost. -->
        <div
          v-for="lang in LANGS"
          v-show="tab === lang.code"
          :id="`slide-panel-${lang.code}`"
          :key="lang.code"
          role="tabpanel"
          :aria-labelledby="`slide-tab-${lang.code}`"
          class="flex flex-col gap-4"
        >
          <Field
            :label="`Title (${lang.code.toUpperCase()})${lang.code === 'en' ? '' : ' - optional'}`"
            :error="errors[`title_${lang.code}`]"
            :hint="lang.code === 'en' ? '' : 'Falls back to English when empty.'"
            :for-id="`slide-title-${lang.code}`"
          >
            <input
              :id="`slide-title-${lang.code}`"
              v-model="form[`title_${lang.code}`]"
              class="adm-input w-full"
              maxlength="120"
              autocomplete="off"
            />
          </Field>
          <Field
            :label="`Description (${lang.code.toUpperCase()})${lang.code === 'en' ? '' : ' - optional'}`"
            :error="errors[`description_${lang.code}`]"
            :hint="lang.code === 'en' ? '' : 'Falls back to English when empty.'"
            :for-id="`slide-desc-${lang.code}`"
          >
            <textarea
              :id="`slide-desc-${lang.code}`"
              v-model="form[`description_${lang.code}`]"
              class="adm-input w-full !h-auto py-2.5 leading-6"
              rows="6"
              maxlength="2000"
            ></textarea>
          </Field>
        </div>
      </div>

      <div class="flex items-center justify-between gap-4">
        <div>
          <p class="text-white text-[14px] font-semibold">Active</p>
          <p class="text-[#9d9d9d] text-[13px]">Inactive slides are hidden from the site.</p>
        </div>
        <Toggle v-model="form.is_active" aria-label="Active" />
      </div>
    </form>
    <template #footer>
      <button class="adm-btn adm-btn-ghost" :disabled="saving" @click="$emit('close')">Cancel</button>
      <button type="submit" form="slide-form" class="adm-btn adm-btn-primary" :disabled="saving">
        {{ saving ? "Saving..." : slide ? "Save changes" : "Add slide" }}
      </button>
    </template>
  </Modal>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";
import { Upload } from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import { mediaUrl } from "@/siteContent";
import Field from "@/components/admin/Field.vue";
import Modal from "@/components/admin/Modal.vue";
import Toggle from "@/components/admin/Toggle.vue";
import { useFormErrors } from "@/components/admin/errors";
import { ACCEPT, checkImageFile, formatBytes } from "@/components/admin/imageFile";
import { toast } from "@/components/admin/toast";

const LANGS = [
  { code: "en", label: "English" },
  { code: "ru", label: "Russian" },
  { code: "zh", label: "Chinese" },
];
const TEXT_FIELDS = LANGS.flatMap((l) => [`title_${l.code}`, `description_${l.code}`]);

const props = defineProps({
  open: Boolean,
  slide: { type: Object, default: null }, // null = create
  maxBytes: { type: Number, default: 0 },
});
const emit = defineEmits(["close", "saved"]);

const form = reactive({ is_active: true, ...Object.fromEntries(TEXT_FIELDS.map((f) => [f, ""])) });
const file = ref(null);
const objectUrl = ref("");
const tab = ref("en");
const saving = ref(false);
const { errors, clear, fail } = useFormErrors(["image", ...TEXT_FIELDS]);

const preview = computed(() => objectUrl.value || (props.slide ? mediaUrl(props.slide.image_url) : ""));
const imageHint = computed(() =>
  props.maxBytes
    ? `JPEG, PNG or WebP, up to ${formatBytes(props.maxBytes)}. Shown at 16:9; other ratios are cropped.`
    : "JPEG, PNG or WebP.",
);
const hasError = (code) => !!(errors[`title_${code}`] || errors[`description_${code}`]);

function revoke() {
  if (objectUrl.value) URL.revokeObjectURL(objectUrl.value);
  objectUrl.value = "";
}
onBeforeUnmount(revoke);

// Reset the form each time the modal opens.
watch(
  () => props.open,
  (open) => {
    if (!open) return;
    revoke();
    file.value = null;
    clear();
    tab.value = "en";
    for (const f of TEXT_FIELDS) form[f] = props.slide?.[f] ?? "";
    form.is_active = props.slide ? props.slide.is_active : true;
  },
  { immediate: true },
);

// Jump to the first tab that has an error.
watch(errors, () => {
  const bad = LANGS.find((l) => hasError(l.code));
  if (bad && !hasError(tab.value)) tab.value = bad.code;
});

function onPick(event) {
  const picked = checkImageFile(event.target.files?.[0], props.maxBytes);
  event.target.value = "";
  if (!picked) return;
  revoke();
  file.value = picked;
  objectUrl.value = URL.createObjectURL(picked);
  errors.image = "";
}

async function save() {
  clear();
  if (!props.slide && !file.value) {
    errors.image = "Choose an image.";
    return;
  }
  saving.value = true;
  try {
    const fields = { ...form, image: file.value };
    const saved = props.slide
      ? await adminApi.content.slides.update(props.slide.id, fields)
      : await adminApi.content.slides.create(fields);
    toast.success(props.slide ? "Slide updated." : "Slide added.");
    emit("saved", saved);
  } catch (err) {
    fail(err, "Could not save the slide.");
  } finally {
    saving.value = false;
  }
}
</script>
