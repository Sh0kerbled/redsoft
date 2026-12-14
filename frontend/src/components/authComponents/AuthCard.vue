<template>
  <div
    class="relative w-full max-w-[1040px] overflow-hidden rounded-[28px] bg-black shadow-[0_0_12px_rgba(255,255,255,0.5)] lg:h-[682px] lg:rounded-[40px]"
  >
    <!-- Decorative rings (desktop only) -->
    <div class="pointer-events-none absolute inset-0 hidden lg:block" aria-hidden="true">
      <NikolayCircles class="absolute left-0 top-0" />
      <NikolayCirclesBlue class="absolute left-[85.6%] top-[78%]" />
    </div>

    <!-- Sign in -->
    <div
      class="flex flex-col items-center justify-center px-6 py-10 transition-all duration-700 ease-in-out sm:px-10 lg:absolute lg:inset-y-0 lg:left-0 lg:z-10 lg:w-[53.75%] lg:py-0"
      :class="
        isSignUpActive
          ? 'max-lg:hidden lg:pointer-events-none lg:translate-x-[86%] lg:opacity-0'
          : 'lg:translate-x-0 lg:opacity-100'
      "
      :aria-hidden="isSignUpActive ? 'true' : undefined"
      :inert="isSignUpActive ? '' : undefined"
    >
      <div class="flex w-full max-w-[479px] flex-col items-center gap-8 lg:gap-[52px]">
        <h1 class="m-0 text-center text-[32px] font-bold leading-tight text-white sm:text-[40px]">
          {{ t("auth.signInTitle") }}
        </h1>
        <div class="flex w-full flex-col items-center gap-5">
          <p class="m-0 text-center text-base text-white sm:text-xl">
            {{ t("auth.signInSubtitle") }}
          </p>
          <form class="flex w-full flex-col gap-3" novalidate @submit.prevent="submitLogin">
            <AuthField
              id="login-email"
              v-model="loginData.email"
              type="email"
              name="email"
              autocomplete="email"
              :label="t('auth.email')"
              :error="loginErrors.email"
              @update:model-value="loginErrors.email = ''"
            />
            <AuthField
              id="login-password"
              v-model="loginData.password"
              type="password"
              name="password"
              autocomplete="current-password"
              :label="t('auth.password')"
              :error="loginErrors.password"
              @update:model-value="loginErrors.password = ''"
            />

            <a
              href="#"
              class="flex justify-center text-base text-white hover:underline sm:text-xl"
              @click.prevent
            >
              {{ t("auth.forgot") }}
            </a>

            <transition name="fade">
              <p v-if="loginError" role="alert" class="m-0 text-center text-[15px] text-red-400">
                {{ loginError }}
              </p>
              <p v-else-if="loginSuccess" role="status" class="m-0 text-center text-[15px] text-green-400">
                {{ loginSuccess }}
              </p>
            </transition>

            <button
              type="submit"
              :disabled="isLoginLoading"
              class="mx-auto flex h-14 w-full max-w-[199px] cursor-pointer items-center justify-center gap-2 rounded-btn bg-primary text-xl font-semibold text-white shadow-primary-glow transition-colors hover:bg-primary-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Loader2 v-if="isLoginLoading" class="size-5 animate-spin" aria-hidden="true" />
              {{ isLoginLoading ? t("auth.signInLoading") : t("auth.signInSubmit") }}
            </button>
          </form>
        </div>

        <p class="m-0 text-center text-base text-ink-30 lg:hidden">
          {{ t("auth.noAccount") }}
          <button
            type="button"
            class="cursor-pointer font-semibold text-white underline underline-offset-4"
            @click="togglePanel"
          >
            {{ t("auth.helloButton") }}
          </button>
        </p>
      </div>
    </div>

    <!-- Sign up -->
    <div
      class="flex flex-col items-center justify-center px-6 py-10 transition-all duration-700 ease-in-out sm:px-10 lg:absolute lg:inset-y-0 lg:right-0 lg:z-10 lg:w-[53.75%] lg:py-0"
      :class="
        isSignUpActive
          ? 'lg:translate-x-0 lg:opacity-100'
          : 'max-lg:hidden lg:pointer-events-none lg:-translate-x-[86%] lg:opacity-0'
      "
      :aria-hidden="isSignUpActive ? undefined : 'true'"
      :inert="isSignUpActive ? undefined : ''"
    >
      <div class="flex w-full max-w-[479px] flex-col items-center gap-8 lg:gap-10">
        <h1 class="m-0 text-center text-[32px] font-bold leading-tight text-white sm:text-[40px]">
          {{ t("auth.signUpTitle") }}
        </h1>
        <div class="flex w-full flex-col items-center gap-5">
          <p class="m-0 text-center text-base text-white sm:text-xl">
            {{ t("auth.signUpSubtitle") }}
          </p>
          <form class="flex w-full flex-col gap-6" novalidate @submit.prevent="submitForm">
            <div class="flex w-full flex-col gap-3">
              <AuthField
                id="register-name"
                v-model="formData.username"
                name="username"
                autocomplete="username"
                :label="t('auth.name')"
                :error="registerErrors.username"
                @update:model-value="registerErrors.username = ''"
              />
              <AuthField
                id="register-email"
                v-model="formData.email"
                type="email"
                name="email"
                autocomplete="email"
                :label="t('auth.email')"
                :error="registerErrors.email"
                @update:model-value="registerErrors.email = ''"
              />
              <AuthField
                id="register-password"
                v-model="formData.password"
                type="password"
                name="password"
                autocomplete="new-password"
                :label="t('auth.password')"
                :error="registerErrors.password"
                @update:model-value="registerErrors.password = ''"
              />

              <div v-if="formData.password" class="flex flex-col gap-2">
                <div class="flex gap-1 px-1" aria-hidden="true">
                  <div
                    v-for="i in 4"
                    :key="i"
                    class="h-1 flex-1 rounded-full transition-all duration-300"
                    :class="passwordStrength >= i ? passwordStrengthColor : 'bg-ink-80'"
                  ></div>
                </div>
                <p class="m-0 ml-1 text-[13px]" :class="passwordStrengthTextColor">
                  {{ t("auth.strength") }}: {{ passwordStrengthLabel }}
                </p>
              </div>
            </div>

            <transition name="fade">
              <p v-if="registerError" role="alert" class="m-0 text-center text-[15px] text-red-400">
                {{ registerError }}
              </p>
              <p v-else-if="registerSuccess" role="status" class="m-0 text-center text-[15px] text-green-400">
                {{ registerSuccess }}
              </p>
            </transition>

            <button
              type="submit"
              :disabled="isRegisterLoading"
              class="mx-auto flex h-14 w-full max-w-[220px] cursor-pointer items-center justify-center gap-2 rounded-btn bg-[#1000bf] text-xl font-semibold text-white shadow-primary-glow transition-colors hover:bg-[#1003a0] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Loader2 v-if="isRegisterLoading" class="size-5 animate-spin" aria-hidden="true" />
              {{ isRegisterLoading ? t("auth.signUpLoading") : t("auth.signUpSubmit") }}
            </button>
          </form>
        </div>

        <p class="m-0 text-center text-base text-ink-30 lg:hidden">
          {{ t("auth.haveAccount") }}
          <button
            type="button"
            class="cursor-pointer font-semibold text-white underline underline-offset-4"
            @click="togglePanel"
          >
            {{ t("auth.welcomeButton") }}
          </button>
        </p>
      </div>
    </div>

    <!-- Sliding overlay (desktop only) -->
    <div
      class="absolute inset-y-0 left-0 z-20 hidden w-[46.25%] items-center justify-center overflow-hidden transition-all duration-700 ease-in-out lg:flex"
      :class="
        isSignUpActive
          ? 'translate-x-0 rounded-[40px_164px_164px_40px]'
          : 'translate-x-[116.2%] rounded-[164px_40px_40px_164px]'
      "
    >
      <div
        class="absolute inset-0 bg-[linear-gradient(90deg,#A33839_0%,#5B0002_100%)] transition-opacity duration-700 ease-in-out"
        :class="isSignUpActive ? 'opacity-0' : 'opacity-100'"
      ></div>
      <div
        class="absolute inset-0 bg-[linear-gradient(90deg,#0B005B_0%,#383BA3_100%)] transition-opacity duration-700 ease-in-out"
        :class="isSignUpActive ? 'opacity-100' : 'opacity-0'"
      ></div>

      <div
        class="absolute inset-0 flex flex-col items-center justify-center gap-10 px-10 transition-all duration-700 ease-in-out"
        :class="
          isSignUpActive
            ? '-translate-x-full pointer-events-none opacity-0'
            : 'translate-x-0 opacity-100'
        "
        :aria-hidden="isSignUpActive ? 'true' : undefined"
        :inert="isSignUpActive ? '' : undefined"
      >
        <h2 class="m-0 text-center text-[32px] font-bold leading-[39px] text-white">
          {{ t("auth.helloTitle") }}
        </h2>
        <p class="m-0 max-w-[339px] text-center text-xl leading-6 text-ink-20">
          {{ t("auth.helloText") }}
        </p>
        <button
          type="button"
          class="flex h-14 min-w-[183px] cursor-pointer items-center justify-center rounded-btn bg-white px-6 text-xl font-semibold text-black transition-colors hover:bg-ink-20"
          @click="togglePanel"
        >
          {{ t("auth.helloButton") }}
        </button>
      </div>

      <div
        class="absolute inset-0 flex flex-col items-center justify-center gap-10 px-10 transition-all duration-700 ease-in-out"
        :class="
          isSignUpActive
            ? 'translate-x-0 opacity-100'
            : 'translate-x-full pointer-events-none opacity-0'
        "
        :aria-hidden="isSignUpActive ? undefined : 'true'"
        :inert="isSignUpActive ? undefined : ''"
      >
        <h2 class="m-0 text-center text-[32px] font-bold leading-[39px] text-white">
          {{ t("auth.welcomeTitle") }}
        </h2>
        <p class="m-0 max-w-[339px] text-center text-xl leading-6 text-ink-20">
          {{ t("auth.welcomeText") }}
        </p>
        <button
          type="button"
          class="flex h-14 min-w-[183px] cursor-pointer items-center justify-center rounded-btn bg-white px-6 text-xl font-semibold text-black transition-colors hover:bg-ink-20"
          @click="togglePanel"
        >
          {{ t("auth.welcomeButton") }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useI18n } from "vue-i18n";
import { Loader2 } from "lucide-vue-next";
import NikolayCircles from "@/assets/NikolayCircles.vue";
import NikolayCirclesBlue from "@/assets/NikolayCirclesBlue.vue";
import AuthField from "./AuthField.vue";
import api, { errorMessage } from "@/api/client";
import { setSession } from "@/auth";
import { safeNext } from "@/utils/safeNext";

const { t } = useI18n();
const router = useRouter();
const route = useRoute();

// Where to go after login: only same-origin paths (see utils/safeNext.js).
const redirectTarget = () => safeNext(route.query.next, location.origin);

const isSignUpActive = ref(false);
const togglePanel = () => {
  isSignUpActive.value = !isSignUpActive.value;
  loginError.value = "";
  loginSuccess.value = "";
  registerError.value = "";
  registerSuccess.value = "";
  loginErrors.value = { email: "", password: "" };
  registerErrors.value = { username: "", email: "", password: "" };
};

const loginData = ref({ email: "", password: "" });
const loginErrors = ref({ email: "", password: "" });
const loginError = ref("");
const loginSuccess = ref("");
const isLoginLoading = ref(false);

const validateEmail = (email) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);

const submitLogin = async () => {
  loginError.value = "";
  loginSuccess.value = "";
  loginErrors.value = { email: "", password: "" };

  let hasError = false;
  if (!validateEmail(loginData.value.email)) {
    loginErrors.value.email = t("auth.errEmail");
    hasError = true;
  }
  if (!loginData.value.password) {
    loginErrors.value.password = t("auth.errPasswordRequired");
    hasError = true;
  }
  if (hasError) return;

  isLoginLoading.value = true;
  try {
    const { data } = await api.post("/accounts/login/", loginData.value);
    setSession(data);
    loginSuccess.value = t("auth.okLogin");
    loginData.value = { email: "", password: "" };
    const target = redirectTarget();
    setTimeout(() => router.push(target), 800);
  } catch (err) {
    loginError.value = errorMessage(err, t("auth.errLogin"));
  } finally {
    isLoginLoading.value = false;
  }
};

// ─── SIGN UP ───────────────────────────────────────────
const formData = ref({ username: "", email: "", password: "" });
const registerErrors = ref({ username: "", email: "", password: "" });
const registerError = ref("");
const registerSuccess = ref("");
const isRegisterLoading = ref(false);

// Password strength indicator
const passwordStrength = computed(() => {
  const p = formData.value.password;
  if (!p) return 0;
  let score = 0;
  if (p.length >= 8) score++;
  if (/[A-Z]/.test(p)) score++;
  if (/[0-9]/.test(p)) score++;
  if (/[^A-Za-z0-9]/.test(p)) score++;
  return score;
});

const passwordStrengthColor = computed(() => {
  if (passwordStrength.value <= 1) return "bg-red-500";
  if (passwordStrength.value === 2) return "bg-orange-400";
  if (passwordStrength.value === 3) return "bg-yellow-400";
  return "bg-green-500";
});

const passwordStrengthTextColor = computed(() => {
  if (passwordStrength.value <= 1) return "text-red-400";
  if (passwordStrength.value === 2) return "text-orange-400";
  if (passwordStrength.value === 3) return "text-yellow-400";
  return "text-green-400";
});

const passwordStrengthLabel = computed(() => {
  if (passwordStrength.value <= 1) return t("auth.strengthWeak");
  if (passwordStrength.value === 2) return t("auth.strengthFair");
  if (passwordStrength.value === 3) return t("auth.strengthGood");
  return t("auth.strengthStrong");
});

const submitForm = async () => {
  registerError.value = "";
  registerSuccess.value = "";
  registerErrors.value = { username: "", email: "", password: "" };

  let hasError = false;
  if (!formData.value.username.trim()) {
    registerErrors.value.username = t("auth.errName");
    hasError = true;
  }
  if (!validateEmail(formData.value.email)) {
    registerErrors.value.email = t("auth.errEmail");
    hasError = true;
  }
  if (formData.value.password.length < 8) {
    registerErrors.value.password = t("auth.errPasswordShort");
    hasError = true;
  }
  if (hasError) return;

  isRegisterLoading.value = true;
  try {
    await api.post("/accounts/register/", formData.value);
    registerSuccess.value = t("auth.okRegister");
    formData.value = { username: "", email: "", password: "" };
    setTimeout(() => {
      isSignUpActive.value = false;
      registerSuccess.value = "";
    }, 1500);
  } catch (err) {
    registerError.value = errorMessage(err, t("auth.errRegister"));
  } finally {
    isRegisterLoading.value = false;
  }
};
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
