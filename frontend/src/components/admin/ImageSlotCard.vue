<template>
  <div class="adm-card p-5 flex flex-col gap-4 min-w-0">
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <h3 class="text-white text-[16px] font-bold">{{ image.label }}</h3>
        <p class="text-[#9d9d9d] text-[13px] mt-0.5">{{ hint }}</p>
      </div>
      <Badge :value="image.is_default ? 'basic' : 'active'" :label="image.is_default ? 'Default' : 'Custom'" />
    </div>

    <div
      class="relative w-full overflow-hidden rounded-[12px] border border-[#2c2c2c] bg-black"
      :style="{ aspectRatio }"
    >
      <img
        :src="preview"
        :alt="`Current image: ${image.label}`"
        class="absolute inset-0 size-full object-cover"
        :class="{ 'opacity-50': busy }"
      />
    </div>

    <div class="flex flex-wrap items-center gap-3">
      <input
        :id="`file-${image.slot}`"
        ref="input"
        type="file"
        class="sr-only"
        :accept="ACCEPT"
        :disabled="busy"
        @change="onPick"
      />
      <label
        :for="`file-${image.slot}`"
        class="adm-btn adm-btn-primary"
        :class="{ 'opacity-50 pointer-events-none': busy }"
      >
        <Upload class="w-4 h-4" /> {{ busy ? "Uploading..." : image.is_default ? "Upload image" : "Replace image" }}
      </label>
      <button v-if="!image.is_default" class="adm-btn adm-btn-ghost" :disabled="busy" @click="reset">
        <RotateCcw class="w-4 h-4" /> Reset to default
      </button>
    </div>
    <p v-if="image.updated_at" class="text-[12px] text-[#7a7a7a]">Updated {{ formatDateTime(image.updated_at) }}</p>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { RotateCcw, Upload } from "lucide-vue-next";
import { adminApi } from "@/api/admin";
import { errorMessage } from "@/api/client";
import { mediaUrl } from "@/siteContent";
import Badge from "@/components/admin/Badge.vue";
import { confirm } from "@/components/admin/confirm";
import { formatDateTime } from "@/components/admin/format";
import { ACCEPT, checkImageFile } from "@/components/admin/imageFile";
import { toast } from "@/components/admin/toast";

const props = defineProps({
  image: { type: Object, required: true }, // { slot, label, url, is_default, updated_at }
  defaultSrc: { type: String, required: true }, // the bundled image
  hint: { type: String, default: "" },
  aspectRatio: { type: String, default: "16 / 9" },
  maxBytes: { type: Number, default: 0 },
});
const emit = defineEmits(["changed"]);

const busy = ref(false);
const input = ref(null);
const preview = computed(() => mediaUrl(props.image.url) || props.defaultSrc);

async function onPick(event) {
  const file = checkImageFile(event.target.files?.[0], props.maxBytes);
  event.target.value = ""; // allow picking the same file again
  if (!file) return;
  busy.value = true;
  try {
    emit("changed", await adminApi.content.setImage(props.image.slot, file));
    toast.success(`${props.image.label} updated.`);
  } catch (err) {
    toast.error(errorMessage(err, "Could not upload the image."));
  } finally {
    busy.value = false;
  }
}

async function reset() {
  const ok = await confirm({
    title: "Reset to default?",
    message: `The custom image for "${props.image.label}" will be deleted and the built-in one shown again.`,
    confirmLabel: "Reset",
  });
  if (!ok) return;
  busy.value = true;
  try {
    emit("changed", await adminApi.content.resetImage(props.image.slot));
    toast.success(`${props.image.label} reset to default.`);
  } catch (err) {
    toast.error(errorMessage(err, "Could not reset the image."));
  } finally {
    busy.value = false;
  }
}
</script>
