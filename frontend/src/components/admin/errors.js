import { reactive } from "vue";
import { errorMessage } from "@/api/client";
import { toast } from "./toast";

const asText = (v) =>
  Array.isArray(v) ? v.map(asText).join(" ") : typeof v === "string" ? v : "";

/**
 * Per-field messages from a DRF 400 response (`{field: [msg]}`), flattened to
 * one string per field. Empty object for anything else.
 */
export function fieldErrors(err) {
  const data = err?.response?.data;
  if (err?.response?.status !== 400 || !data || typeof data !== "object") return {};
  return Object.fromEntries(
    Object.entries(data)
      .map(([k, v]) => [k, asText(v)])
      .filter(([, v]) => v),
  );
}

/**
 * Form error helper: field errors go next to `fields`, everything else
 * (non-field errors, 403, 5xx, network) becomes an error toast.
 *   const { errors, clear, fail } = useFormErrors(["username", "email"]);
 */
export function useFormErrors(fields) {
  const errors = reactive(Object.fromEntries(fields.map((f) => [f, ""])));
  const clear = () => fields.forEach((f) => (errors[f] = ""));
  function fail(err, fallback = "Request failed.") {
    clear();
    const fe = fieldErrors(err);
    let placed = false;
    for (const f of fields) {
      if (fe[f]) {
        errors[f] = fe[f];
        placed = true;
      }
    }
    if (!placed) toast.error(errorMessage(err, fallback));
  }
  return { errors, clear, fail };
}
