<template>
  <section id="pricing" class="relative font-sans text-white">
    <Container class="py-16 md:py-24">
      <div data-aos="fade-up">
        <SectionTitle
          :title="t('pricing.title')"
          :subtitle="t('pricing.subtitle')"
          class="[&>h2]:leading-[normal] [&>p]:mt-3 [&>p]:max-w-[546px] [&>p]:font-normal [&>p]:leading-[normal] [&>p]:text-ink-30 md:[&>p]:mt-6"
        />
        <p
          v-if="!paymentsEnabled"
          class="m-0 mt-4 text-center text-base text-ink-50"
          role="status"
        >
          {{ t("pricing.paymentsUnavailable") }}
        </p>
      </div>

      <ul
        class="m-0 mx-auto mt-8 grid max-w-[360px] list-none grid-cols-1 gap-6 p-0 md:mt-16 wide:max-w-[1040px] wide:grid-cols-3 wide:gap-10"
      >
        <li
          v-for="(plan, index) in plans"
          :key="plan.key"
          class="relative flex"
        >
          <!-- Glow behind the card (Figma "Ellipse 156"); blur is baked into the SVG.
               -z-10 puts it in the page background layer (Home is isolate), so it sits behind
               every section's content; data-aos lives on the article so the li creates no stacking context. -->
          <img
            :src="glow"
            alt=""
            aria-hidden="true"
            class="pointer-events-none absolute -z-10 left-1/2 size-[800px] max-w-none -translate-x-1/2 -translate-y-1/2"
            :class="plan.key === 'pro' ? 'top-[359px]' : 'top-[160px]'"
          />

          <article
            data-aos="fade-up"
            :data-aos-delay="index * 100"
            class="relative z-10 flex w-full flex-col overflow-hidden rounded-[20px] px-5 pb-8 pt-7 md:px-7"
            :class="
              plan.key === 'pro'
                ? 'bg-linear-to-b from-white/0 to-primary/32 to-90%'
                : 'bg-linear-to-b from-primary/32 from-10% to-white/0'
            "
            :aria-labelledby="`plan-${plan.key}`"
          >
            <img
              :src="pattern"
              alt=""
              aria-hidden="true"
              class="pointer-events-none absolute -left-[1.4%] -top-[3.52%] h-[210.49%] w-[106.64%] max-w-none opacity-10"
            />

            <div class="relative flex flex-col gap-3">
              <h3 :id="`plan-${plan.key}`" class="m-0 text-[32px] font-bold leading-[normal] text-white">
                {{ t(`pricing.plans.${plan.key}.name`) }}
              </h3>
              <p class="m-0 text-xl leading-[normal] text-ink-30">
                {{ plan.price ? t("pricing.perMonth", { price: plan.price }) : t("pricing.free") }}
              </p>
            </div>

            <ul class="relative m-0 mt-10 flex list-none flex-col gap-2 p-0">
              <li
                v-for="n in plan.features"
                :key="n"
                class="flex items-center gap-2 font-inter text-lg font-light text-white md:text-xl"
              >
                <IconCheck class="size-6 shrink-0" />
                <span>{{ t(`pricing.plans.${plan.key}.features.${n - 1}`) }}</span>
              </li>
            </ul>

            <div class="relative mt-auto flex justify-center pt-20">
              <Button v-if="plan.key === 'basic'" glow disabled :class="buttonClass">
                {{ t("pricing.currentPlan") }}
              </Button>
              <Button
                v-else
                glow
                :disabled="!canBuy(plan.key)"
                :class="buttonClass"
                @click="subscribe(plan.key)"
              >
                {{ buttonLabel(plan.key) }}
              </Button>
            </div>
          </article>
        </li>
      </ul>
    </Container>
  </section>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useI18n } from "vue-i18n";
import api, { errorMessage } from "@/api/client";
import { isLoggedIn } from "@/auth";
import Container from "@/components/ui/Container.vue";
import SectionTitle from "@/components/ui/SectionTitle.vue";
import Button from "@/components/ui/Button.vue";
import IconCheck from "@/components/ui/icons/IconCheck.vue";
import pattern from "@/assets/images/pattern.webp";
import glow from "@/assets/images/pricing-glow.svg";

const { t } = useI18n();
const router = useRouter();
const loadingPlan = ref(null);
// Assume enabled until the backend says otherwise, so buttons don't flicker.
const paymentsEnabled = ref(true);
const currentPlan = ref("basic");

onMounted(async () => {
  try {
    const { data } = await api.get("/payments/config/");
    paymentsEnabled.value = data.enabled;
  } catch {
    paymentsEnabled.value = false;
  }
  if (isLoggedIn.value) {
    try {
      const { data } = await api.get("/payments/my-subscription/");
      currentPlan.value = data.plan;
    } catch {
      /* not critical: keep showing "basic" */
    }
  }
});

const canBuy = (plan) =>
  paymentsEnabled.value && !loadingPlan.value && currentPlan.value !== plan;

const buttonLabel = (plan) => {
  if (currentPlan.value === plan) return t("pricing.currentPlan");
  if (!paymentsEnabled.value) return t("pricing.unavailable");
  return loadingPlan.value === plan ? t("pricing.loading") : t("pricing.activate");
};

// `features` is the number of entries in pricing.plans.<key>.features (locale files).
const plans = [
  { key: "basic", price: null, features: 3 },
  { key: "pro", price: "9.99", features: 6 },
  { key: "ultimate", price: "19.99", features: 7 },
];

const buttonClass =
  "min-w-[186px] px-6 py-3 text-xl font-normal disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-primary";

const subscribe = async (plan) => {
  if (!isLoggedIn.value) {
    router.push("/auth");
    return;
  }

  loadingPlan.value = plan;
  try {
    const { data } = await api.post("/payments/create-subscription/", { plan });
    // Only ever leave the site for PayPal.
    const url = new URL(data.approval_url);
    if (url.protocol !== "https:" || !/(^|\.)paypal\.com$/.test(url.hostname)) {
      throw new Error("Unexpected payment URL");
    }
    window.location.href = url.href;
  } catch (err) {
    alert(errorMessage(err, t("pricing.error")));
  } finally {
    loadingPlan.value = null;
  }
};
</script>
