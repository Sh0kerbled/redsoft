// Dates are always shown in UTC: the date inputs send/read UTC dates
// (fromDateInput/toDateInput), so the day an admin picks is the day shown,
// whatever their browser's timezone.
const dateFmt = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});
const dateTimeFmt = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "UTC",
  timeZoneName: "short",
});
const moneyFmt = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});
const numberFmt = new Intl.NumberFormat("en-US");
const relativeFmt = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

export const formatDate = (v) => (v ? dateFmt.format(new Date(v)) : "—");
export const formatDateTime = (v) => (v ? dateTimeFmt.format(new Date(v)) : "—");
export const formatMoney = (v) => moneyFmt.format(Number(v) || 0);
export const formatNumber = (v) => numberFmt.format(Number(v) || 0);

export function timeAgo(v) {
  if (!v) return "never";
  const seconds = (new Date(v).getTime() - Date.now()) / 1000;
  const units = [
    ["year", 31536000],
    ["month", 2592000],
    ["week", 604800],
    ["day", 86400],
    ["hour", 3600],
    ["minute", 60],
  ];
  for (const [unit, size] of units) {
    if (Math.abs(seconds) >= size) {
      return relativeFmt.format(Math.round(seconds / size), unit);
    }
  }
  return "just now";
}

/** ISO datetime -> value for <input type="date">. */
export const toDateInput = (v) => (v ? String(v).slice(0, 10) : "");
/** <input type="date"> value -> ISO datetime at end of that day (UTC), or null. */
export const fromDateInput = (v) => (v ? `${v}T23:59:59Z` : null);

/** Today's date (UTC) as YYYY-MM-DD, for the `min` of expiry date inputs. */
export const todayUtc = () => new Date().toISOString().slice(0, 10);

/** "user.update" -> "User update" */
export const humanizeAction = (action = "") =>
  action
    .replace(/[._]/g, " ")
    .replace(/^\w/, (c) => c.toUpperCase());
