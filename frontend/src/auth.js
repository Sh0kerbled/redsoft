import { reactive, computed } from "vue";

// Single source of truth for the session. Components read `auth` directly and
// stay in sync without custom window events.
const KEYS = {
  access: "access",
  refresh: "refresh",
  username: "username",
  isStaff: "is_staff",
  isSuperuser: "is_superuser",
};
const BOOL_FIELDS = new Set(["isStaff", "isSuperuser"]);

const read = (field) => {
  const raw = localStorage.getItem(KEYS[field]) || "";
  return BOOL_FIELDS.has(field) ? raw === "1" : raw;
};

export const auth = reactive({
  access: read("access"),
  refresh: read("refresh"),
  username: read("username"),
  // UI hints only: the backend enforces permissions on every admin request.
  isStaff: read("isStaff"),
  isSuperuser: read("isSuperuser"),
});

export const isLoggedIn = computed(() => !!auth.access);
export const isStaff = computed(() => isLoggedIn.value && auth.isStaff);
export const isSuperuser = computed(() => isLoggedIn.value && auth.isSuperuser);

function persist(field, value) {
  const stored = BOOL_FIELDS.has(field) ? (value ? "1" : "") : value;
  if (stored) localStorage.setItem(KEYS[field], stored);
  else localStorage.removeItem(KEYS[field]);
}

export function setTokens({ access, refresh }) {
  auth.access = access || "";
  persist("access", auth.access);
  // SimpleJWT returns a new refresh token only when rotation is enabled.
  if (refresh) {
    auth.refresh = refresh;
    persist("refresh", refresh);
  }
}

/** Store profile fields from a login response `user` or GET /accounts/me/. */
export function setUser(user) {
  auth.username = user?.username || "";
  auth.isStaff = !!user?.is_staff;
  auth.isSuperuser = !!user?.is_superuser;
  for (const field of ["username", "isStaff", "isSuperuser"]) {
    persist(field, auth[field]);
  }
}

export function setSession({ access, refresh, user }) {
  setTokens({ access, refresh });
  setUser(user);
}

export function clearAuth() {
  for (const field of Object.keys(KEYS)) {
    auth[field] = BOOL_FIELDS.has(field) ? false : "";
    persist(field, auth[field]);
  }
}

// Keep tabs in sync: logging out in one tab logs out the others.
window.addEventListener("storage", (e) => {
  const field = Object.keys(KEYS).find((k) => KEYS[k] === e.key);
  if (field) {
    auth[field] = BOOL_FIELDS.has(field)
      ? e.newValue === "1"
      : e.newValue || "";
  }
});
