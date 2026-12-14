// Validates a post-login redirect target (`?next=`). Returns a same-origin
// "path?query#hash" string, or "/" for anything else (open-redirect guard).
// Control chars and whitespace are rejected because browsers strip tab/newline
// when parsing URLs, turning "/\t/evil.com" into "//evil.com".
export function safeNext(next, origin) {
  if (typeof next !== "string" || !next.startsWith("/")) return "/";
  if (/[\u0000- \u007f]/.test(next)) return "/";
  try {
    const u = new URL(next, origin);
    return u.origin === origin ? u.pathname + u.search + u.hash : "/";
  } catch {
    return "/";
  }
}
