<template>
  <header
    ref="headerRoot"
    class="relative w-full border-b border-ink-80 bg-black font-sans"
  >
    <div
      class="relative mx-auto flex h-20 w-full max-w-site items-center justify-between px-4 lg:grid lg:h-[100px] lg:grid-cols-[1fr_auto_1fr] lg:px-8 wide:px-16"
    >
      <RouterLink
        to="/"
        class="justify-self-start"
        aria-label="REDSOFT"
        @click="scrollTop"
      >
        <Logo class="size-10 lg:size-[52px]" />
      </RouterLink>

      <!-- Desktop links pill -->
      <nav
        :aria-label="t('nav.mainMenu')"
        class="hidden items-center gap-2 rounded-pill border border-ink-80 px-4 py-2 lg:flex wide:gap-10 wide:px-10"
      >
        <a
          v-for="link in menuLinks"
          :key="link.id"
          :href="`#${link.id}`"
          class="whitespace-nowrap px-3 py-2 text-base font-medium text-ink-50 transition-colors hover:text-white"
          @click.prevent="scrollToSection(link.id)"
        >
          {{ t(link.label) }}
        </a>
      </nav>

      <div class="flex items-center gap-4 justify-self-end lg:gap-6">
        <!-- Language switch (desktop; on mobile it lives in the menu panel) -->
        <div ref="langRoot" class="relative hidden lg:block">
          <button
            type="button"
            class="group flex cursor-pointer items-center gap-[3px]"
            aria-haspopup="menu"
            :aria-expanded="isLangOpen"
            :aria-label="t('nav.language')"
            @click="toggleLang"
          >
            <IconGlobe
              class="size-6 transition-colors group-hover:text-white"
              :class="isLangOpen ? 'text-white' : 'text-ink-50'"
            />
            <span
              class="text-base font-medium transition-colors group-hover:text-white"
              :class="isLangOpen ? 'text-white' : 'text-ink-50'"
            >
              {{ selectedLang.label }}
            </span>
          </button>

          <transition
            enter-active-class="transition duration-100 ease-out"
            enter-from-class="scale-95 opacity-0"
            enter-to-class="scale-100 opacity-100"
            leave-active-class="transition duration-75 ease-in"
            leave-from-class="scale-100 opacity-100"
            leave-to-class="scale-95 opacity-0"
          >
            <ul
              v-if="isLangOpen"
              role="menu"
              class="absolute right-0 z-50 m-0 mt-2 flex w-24 list-none flex-col overflow-hidden rounded-lg border border-ink-80 bg-ink-90 py-1 pl-0 shadow-lg"
            >
              <li v-for="lang in LANGUAGES" :key="lang.code" role="none">
                <button
                  type="button"
                  role="menuitem"
                  class="w-full cursor-pointer px-4 py-2 text-left text-[15px] font-medium transition-colors hover:bg-ink-80 hover:text-white"
                  :class="
                    selectedLang.code === lang.code
                      ? 'bg-ink-80 text-white'
                      : 'text-ink-50'
                  "
                  @click="selectLanguage(lang.code)"
                >
                  {{ lang.label }}
                </button>
              </li>
            </ul>
          </transition>
        </div>

        <Button
          v-if="!isLoggedIn"
          to="/auth"
          class="h-10 px-3 text-xs font-semibold lg:h-11 lg:text-base"
        >
          {{ t("nav.signIn") }}
        </Button>

        <div v-else ref="profileRoot" class="relative">
          <Button
            class="h-10 max-w-[160px] gap-1 px-3 text-xs font-semibold lg:h-11 lg:text-base"
            aria-haspopup="menu"
            :aria-expanded="isProfileOpen"
            @click="toggleProfile"
          >
            <User class="size-5 shrink-0 lg:size-6" aria-hidden="true" />
            <span class="truncate">{{ username }}</span>
          </Button>

          <transition
            enter-active-class="transition duration-150 ease-out"
            enter-from-class="scale-95 opacity-0"
            enter-to-class="scale-100 opacity-100"
            leave-active-class="transition duration-100 ease-in"
            leave-from-class="scale-100 opacity-100"
            leave-to-class="scale-95 opacity-0"
          >
            <div
              v-if="isProfileOpen"
              class="absolute right-0 top-full z-50 mt-2 w-[264px] overflow-hidden rounded-[20px] bg-white shadow-xl"
            >
              <div class="flex flex-col gap-3 px-6 py-5">
                <div
                  class="flex items-center gap-3 border-b border-gray-200 pb-3"
                >
                  <div
                    class="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary"
                  >
                    <span class="text-base font-bold text-white">
                      {{ username[0]?.toUpperCase() }}
                    </span>
                  </div>
                  <div class="flex min-w-0 flex-col">
                    <span class="truncate text-base font-semibold text-black">
                      {{ username }}
                    </span>
                    <span class="text-[13px] text-gray-500">
                      {{ t("nav.steamAccount") }}
                    </span>
                  </div>
                </div>

                <Button
                  v-if="isStaff"
                  to="/admin"
                  variant="outline"
                  class="h-11 w-full gap-2 text-base font-semibold"
                  @click="isProfileOpen = false"
                >
                  <ShieldCheck class="size-[18px]" aria-hidden="true" />
                  {{ t("nav.adminPanel") }}
                </Button>

                <button
                  type="button"
                  class="mt-1 flex h-11 w-full cursor-pointer items-center justify-center gap-2 rounded-btn bg-black text-base font-semibold text-white transition-colors hover:bg-ink-90"
                  @click="logout"
                >
                  <LogOut class="size-[18px]" aria-hidden="true" />
                  {{ t("nav.signOut") }}
                </button>
              </div>
            </div>
          </transition>
        </div>

        <!-- Mobile hamburger -->
        <button
          type="button"
          class="flex size-10 cursor-pointer items-center justify-center text-white lg:hidden"
          aria-controls="mobile-menu"
          :aria-expanded="isMenuOpen"
          :aria-label="isMenuOpen ? t('nav.closeMenu') : t('nav.openMenu')"
          @click="toggleMenu"
        >
          <IconClose v-if="isMenuOpen" class="size-10" />
          <IconHamburger v-else class="size-10" />
        </button>
      </div>
    </div>

    <!-- Mobile menu panel -->
    <transition
      enter-active-class="transition duration-150 ease-out"
      enter-from-class="-translate-y-2 opacity-0"
      enter-to-class="translate-y-0 opacity-100"
      leave-active-class="transition duration-100 ease-in"
      leave-from-class="translate-y-0 opacity-100"
      leave-to-class="-translate-y-2 opacity-0"
    >
      <div
        v-if="isMenuOpen"
        id="mobile-menu"
        class="absolute inset-x-0 top-full border-b border-ink-80 bg-black px-4 pb-6 pt-2 lg:hidden"
      >
        <nav :aria-label="t('nav.mainMenu')" class="flex flex-col">
          <a
            v-for="link in menuLinks"
            :key="link.id"
            :href="`#${link.id}`"
            class="border-b border-ink-90 py-4 text-base font-medium text-ink-50 transition-colors hover:text-white"
            @click.prevent="goToSection(link.id)"
          >
            {{ t(link.label) }}
          </a>
        </nav>

        <div
          class="mt-5 flex items-center gap-2"
          role="group"
          :aria-label="t('nav.language')"
        >
          <IconGlobe class="mr-1 size-6 text-ink-50" />
          <button
            v-for="lang in LANGUAGES"
            :key="lang.code"
            type="button"
            class="cursor-pointer rounded-btn border px-3 py-2 text-sm font-medium transition-colors"
            :class="
              selectedLang.code === lang.code
                ? 'border-primary bg-primary text-white'
                : 'border-ink-80 text-ink-50 hover:text-white'
            "
            :aria-pressed="selectedLang.code === lang.code"
            @click="selectLanguage(lang.code)"
          >
            {{ lang.label }}
          </button>
        </div>
      </div>
    </transition>
  </header>
</template>

<script setup>
import { ref, computed, watch } from "vue";
import { RouterLink, useRouter, useRoute } from "vue-router";
import { onClickOutside, onKeyStroke, useMediaQuery } from "@vueuse/core";
import { useI18n } from "vue-i18n";
import { ShieldCheck, User, LogOut } from "lucide-vue-next";
import Logo from "@/assets/logo.vue";
import Button from "@/components/ui/Button.vue";
import IconGlobe from "@/components/ui/icons/IconGlobe.vue";
import IconHamburger from "@/components/ui/icons/IconHamburger.vue";
import IconClose from "@/components/ui/icons/IconClose.vue";
import { auth, isLoggedIn, isStaff, clearAuth } from "@/auth";
import api from "@/api/client";
import { LANGUAGES, setLanguage } from "@/i18n";
import { scrollToSection } from "@/utils/scroll";

const { t, locale } = useI18n();
const router = useRouter();
const route = useRoute();

const username = computed(() => auth.username || t("nav.profile"));

const menuLinks = [
  { id: "about", label: "nav.about" },
  { id: "features", label: "nav.features" },
  { id: "faq", label: "nav.faq" },
  { id: "pricing", label: "nav.pricing" },
];

const selectedLang = computed(
  () => LANGUAGES.find((l) => l.code === locale.value) ?? LANGUAGES.find((l) => l.code === "en"),
);
const selectLanguage = (code) => {
  setLanguage(code);
  isLangOpen.value = false;
};

// Dropdowns and the mobile menu open on click and close on outside click,
// Escape or navigation. There is no hover logic.
const headerRoot = ref(null);
const profileRoot = ref(null);
const langRoot = ref(null);
const isMenuOpen = ref(false);
const isProfileOpen = ref(false);
const isLangOpen = ref(false);

const toggleMenu = () => {
  isMenuOpen.value = !isMenuOpen.value;
  isProfileOpen.value = false;
};
const toggleProfile = () => {
  isProfileOpen.value = !isProfileOpen.value;
  if (isProfileOpen.value) isLangOpen.value = false;
};
const toggleLang = () => {
  isLangOpen.value = !isLangOpen.value;
  if (isLangOpen.value) isProfileOpen.value = false;
};
const closeAll = () => {
  isMenuOpen.value = false;
  isProfileOpen.value = false;
  isLangOpen.value = false;
};

onClickOutside(headerRoot, () => (isMenuOpen.value = false));
onClickOutside(profileRoot, () => (isProfileOpen.value = false));
onClickOutside(langRoot, () => (isLangOpen.value = false));
onKeyStroke("Escape", closeAll);
watch(() => route.fullPath, closeAll);

// The hamburger is hidden from lg up, so drop the open state when resizing there.
const isDesktop = useMediaQuery("(min-width: 1024px)");
watch(isDesktop, (desktop) => {
  if (desktop) isMenuOpen.value = false;
});

const goToSection = (id) => {
  isMenuOpen.value = false;
  scrollToSection(id);
};

const scrollTop = () => {
  isMenuOpen.value = false;
  if (route.path === "/") window.scrollTo({ top: 0, behavior: "smooth" });
};

const logout = () => {
  // Revoke the refresh token server-side; don't block the UI on it.
  if (auth.refresh) {
    api.post("/accounts/logout/", { refresh: auth.refresh }).catch(() => {});
  }
  clearAuth();
  isProfileOpen.value = false;
  router.push("/auth");
};
</script>
