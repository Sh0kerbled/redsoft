import { createI18n } from "vue-i18n";
import en from "./locales/en";
import ru from "./locales/ru";
import zh from "./locales/zh";

// Languages offered in the navbar switch. `html` is the BCP 47 tag written to
// <html lang> (it also drives CJK font selection in the browser).
export const LANGUAGES = [
  { code: "ru", label: "Rus", html: "ru" },
  { code: "en", label: "Eng", html: "en" },
  { code: "zh", label: "中文", html: "zh-CN" },
];

const find = (code) => LANGUAGES.find((l) => l.code === code);

// An unknown or stale stored value (e.g. a removed language) falls back to en.
const initial = find(localStorage.getItem("lang"))?.code ?? "en";

const i18n = createI18n({
  legacy: false,
  locale: initial,
  fallbackLocale: "en",
  messages: { en, ru, zh },
});

document.documentElement.lang = find(initial).html;

export function setLanguage(code) {
  const lang = find(code);
  if (!lang) return;
  i18n.global.locale.value = code;
  localStorage.setItem("lang", code);
  document.documentElement.lang = lang.html;
}

export default i18n;
