import api from "@/api/client";

const BASE = "/admin-api";

/** Drop empty filter values so they don't end up as `?search=&plan=`. */
function clean(params = {}) {
  return Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v != null),
  );
}

const get = (url, params) =>
  api.get(`${BASE}${url}`, { params: clean(params) }).then((r) => r.data);
const post = (url, body) => api.post(`${BASE}${url}`, body).then((r) => r.data);
const patch = (url, body) =>
  api.patch(`${BASE}${url}`, body).then((r) => r.data);
const del = (url) => api.delete(`${BASE}${url}`).then((r) => r.data);

/**
 * With `responseType: "blob"` axios hands error bodies back as a Blob too, so
 * errorMessage() would find no `detail`. Decode them back into JSON.
 */
async function unwrapBlobError(err) {
  const data = err?.response?.data;
  if (data instanceof Blob) {
    try {
      err.response.data = JSON.parse(await data.text());
    } catch {
      err.response.data = null;
    }
  }
  return err;
}

/** Download a CSV through the API client (it needs the auth header). */
async function download(url, params, fallbackName) {
  let response;
  try {
    response = await api.get(`${BASE}${url}`, {
      params: clean(params),
      responseType: "blob",
      timeout: 60000,
    });
  } catch (err) {
    throw await unwrapBlobError(err);
  }
  const disposition = response.headers["content-disposition"] || "";
  const match = disposition.match(/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i);
  const name = match ? decodeURIComponent(match[1]) : fallbackName;
  const href = URL.createObjectURL(response.data);
  const a = document.createElement("a");
  a.href = href;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}

/**
 * Multipart request (file uploads). Plain objects become form fields: booleans
 * as "true"/"false", null/undefined skipped, File/Blob as files. Don't set a
 * Content-Type: the browser adds the multipart boundary.
 */
function upload(method, url, fields) {
  const form = new FormData();
  for (const [key, value] of Object.entries(fields)) {
    if (value == null) continue;
    form.append(key, typeof value === "boolean" ? String(value) : value);
  }
  return api
    .request({ method, url: `${BASE}${url}`, data: form, timeout: 60000 })
    .then((r) => r.data);
}

const BULK_ACTIONS = ["activate", "deactivate", "delete"];
const today = () => new Date().toISOString().slice(0, 10);

export const adminApi = {
  stats: () => get("/stats/"),
  system: () => get("/system/"),

  users: {
    list: (params) => get("/users/", params),
    get: (id) => get(`/users/${id}/`),
    create: (body) => post("/users/", body),
    update: (id, body) => patch(`/users/${id}/`, body),
    remove: (id) => del(`/users/${id}/`),
    setPassword: (id, password) =>
      post(`/users/${id}/set-password/`, { password }),
    // `force` replaces a live PayPal subscription (and cancels it in PayPal).
    grantSubscription: (id, plan, expiresAt, force = false) =>
      post(`/users/${id}/grant-subscription/`, {
        plan,
        expires_at: expiresAt || null,
        ...(force ? { force: true } : {}),
      }),
    revokeSubscription: (id) => post(`/users/${id}/revoke-subscription/`),
    bulk: (ids, action) => {
      if (!BULK_ACTIONS.includes(action)) {
        return Promise.reject(new Error(`Unknown bulk action: ${action}`));
      }
      return post("/users/bulk/", { ids, action });
    },
    exportCsv: (params) =>
      download("/users/export/", params, `users-${today()}.csv`),
  },

  subscriptions: {
    list: (params) => get("/subscriptions/", params),
    update: (id, body) => patch(`/subscriptions/${id}/`, body),
    remove: (id) => del(`/subscriptions/${id}/`),
    exportCsv: (params) =>
      download(
        "/subscriptions/export/",
        params,
        `subscriptions-${today()}.csv`,
      ),
  },

  auditLog: {
    list: (params) => get("/audit-log/", params),
  },

  content: {
    // { max_bytes, max_dimension, images: [{ slot, label, url, is_default, updated_at }] }
    images: () => get("/content/images/"),
    setImage: (slot, file) => upload("put", `/content/images/${slot}/`, { image: file }),
    // Back to the bundled default.
    resetImage: (slot) => del(`/content/images/${slot}/`),

    slides: {
      list: () => get("/content/slides/"),
      // `fields`: image (File), title_en/ru/zh, description_en/ru/zh, is_active.
      // Always send is_active: multipart treats a missing flag as false.
      create: (fields) => upload("post", "/content/slides/", fields),
      update: (id, fields) => upload("patch", `/content/slides/${id}/`, fields),
      setActive: (id, isActive) =>
        patch(`/content/slides/${id}/`, { is_active: isActive }),
      remove: (id) => del(`/content/slides/${id}/`),
      // `ids`: every slide id in the new order; resolves to the reordered list.
      reorder: (ids) => post("/content/slides/reorder/", { ids }),
    },
  },
};

/** True when the request failed because the user isn't staff. */
export const isForbidden = (err) => err?.response?.status === 403;
