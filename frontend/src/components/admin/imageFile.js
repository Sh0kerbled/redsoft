import { toast } from "./toast";

export const ACCEPT = "image/jpeg,image/png,image/webp";
const TYPES = ACCEPT.split(",");

/**
 * UX-only pre-check of a chosen file (type and size); the server re-validates
 * everything. Returns the file when it looks fine, else toasts and returns null.
 */
export function checkImageFile(file, maxBytes) {
  if (!file) return null;
  if (!TYPES.includes(file.type)) {
    toast.error("Choose a JPEG, PNG or WebP image.");
    return null;
  }
  if (maxBytes && file.size > maxBytes) {
    toast.error(`The file is too large (maximum ${formatBytes(maxBytes)}).`);
    return null;
  }
  return file;
}

export function formatBytes(bytes) {
  return bytes >= 1024 * 1024
    ? `${+(bytes / 1024 / 1024).toFixed(1)} MB`
    : `${Math.round(bytes / 1024)} KB`;
}
