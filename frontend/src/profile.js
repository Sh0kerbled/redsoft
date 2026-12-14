import api from "@/api/client";
import { isLoggedIn, setUser } from "@/auth";

let pending = null;

/**
 * Refresh the stored profile flags (username, is_staff, is_superuser) from
 * GET /accounts/me/ once per page load, so a role change made elsewhere shows
 * up without logging in again. Failures are ignored: the stored values stay
 * and the backend enforces permissions on every request anyway.
 */
export function refreshProfileOnce() {
  if (!isLoggedIn.value) return Promise.resolve();
  pending ??= api
    .get("/accounts/me/")
    .then(({ data }) => {
      // A 401 handled by the client may have cleared the session meanwhile.
      if (isLoggedIn.value) setUser(data);
    })
    .catch(() => {});
  return pending;
}
