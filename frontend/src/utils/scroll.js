import router from "@/router";

// Smooth-scroll to a section by element id. The sticky navbar offset comes from
// `scroll-padding-top` on <html> (see main.css), so callers don't deal with it.
// On pages that don't contain the section (Auth, 404, payment pages) it
// navigates to `/#id` instead; the router's scrollBehavior does the scroll.
export function scrollToSection(id) {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  else router.push({ path: "/", hash: `#${id}` });
}
