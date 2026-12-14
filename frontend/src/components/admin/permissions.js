import { auth, isSuperuser } from "@/auth";

/**
 * UI hint mirroring the server rule: only superusers may act on OTHER staff
 * accounts (anyone may act on themselves and on plain users). The backend
 * enforces this on every request; this only hides what would be refused.
 */
export function canManageUser(target) {
  if (!target) return false;
  if (isSuperuser.value) return true;
  if (target.username === auth.username) return true;
  return !(target.is_staff || target.is_superuser);
}
