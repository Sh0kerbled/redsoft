import { computed, nextTick, reactive } from "vue";
import AOS from "aos";
import api from "@/api/client";
import heroDashboard from "@/assets/images/hero-dashboard.webp";
import overviewPoster from "@/assets/images/overview-poster.webp";
import featureMain from "@/assets/images/feature-main.webp";
import featureGame from "@/assets/images/feature-game.webp";
import featureAccounts from "@/assets/images/feature-accounts.webp";

// Admin-managed site content (GET /content/site/), fetched once and shared.
// Every image has a bundled default, so the site works with no content at all
// and when the request fails.

/** Bundled images for the replaceable slots (keys match the backend's slots). */
export const DEFAULT_IMAGES = {
  hero: heroDashboard,
  overview_poster: overviewPoster,
};

/** Bundled Features slides; their copy lives in the i18n files under features.<id>. */
export const DEFAULT_SLIDES = [
  { id: "main", image: featureMain },
  { id: "game", image: featureGame },
  { id: "accounts", image: featureAccounts },
];

/** Uploaded files come back as `/media/...`; follow VITE_API_URL when the API is on another origin. */
export const mediaUrl = (url) =>
  url && url.startsWith("/") ? `${import.meta.env.VITE_API_URL || ""}${url}` : url;

/** Text for the current locale, falling back to English. */
export const pickText = (byLocale, locale) => byLocale?.[locale] || byLocale?.en || "";

const state = reactive({ loaded: false, images: {}, slides: [] });
let inflight = null;

/**
 * Fetch the content once. `force` refetches (the admin panel calls it after a
 * change so the site doesn't show stale content until a page reload).
 */
export function loadSiteContent({ force = false } = {}) {
  if (inflight && !force) return inflight;
  inflight = api
    .get("/content/site/", { timeout: 5000 })
    .then(({ data }) => {
      state.images = data?.images ?? {};
      state.slides = Array.isArray(data?.feature_slides) ? data.feature_slides : [];
    })
    .catch(() => {
      // Keep whatever we had; the bundled defaults take over.
    })
    .finally(() => {
      state.loaded = true;
      // Heights may have changed since AOS measured the page.
      nextTick(() => AOS.refresh());
    });
  return inflight;
}

/**
 * Components use this. `imageSrc(slot)` is `undefined` until the content has
 * loaded (so the default isn't shown and then swapped for an override), and the
 * override or the bundled default afterwards.
 */
export function useSiteContent() {
  loadSiteContent();
  return {
    loaded: computed(() => state.loaded),
    imageSrc: (slot) =>
      state.loaded ? mediaUrl(state.images[slot]) || DEFAULT_IMAGES[slot] : undefined,
    // Raw slides from the API (empty = use the bundled ones).
    slides: computed(() => state.slides),
  };
}
