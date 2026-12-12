import { format, parseISO } from "date-fns";

/** Formats a decimal string without converting it to a float. */
export function formatAmount(value) {
  if (value === null || value === undefined) return "—";
  const text = String(value);
  const negative = text.startsWith("-");
  const [whole = "0", fraction = ""] = text.replace("-", "").split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0");
  const cents = /[1-9]/.test(fraction) ? `,${fraction.padEnd(2, "0").slice(0, 2)}` : "";
  return `${negative ? "−" : ""}${grouped}${cents}`;
}

export const formatMoney = (value) =>
  value === null || value === undefined ? "—" : `${formatAmount(value)}\u00a0so‘m`;

/** "2.500" -> "2,5" */
export const formatQuantity = (value) =>
  value.includes(".") ? value.replace(/0+$/, "").replace(".", ",").replace(/,$/, "") : value;

export const formatDate = (iso) => (iso ? format(parseISO(iso), "dd.MM.yyyy") : "—");

export const formatDateTime = (iso) => (iso ? format(parseISO(iso), "dd.MM.yyyy HH:mm") : "—");

export const formatTime = (iso) => (iso ? format(parseISO(iso), "HH:mm") : "—");

/** "09:00:00" -> "09:00" */
export const shortTime = (value) => value.slice(0, 5);

export function formatPhone(phone) {
  const m = /^\+998(\d{2})(\d{3})(\d{2})(\d{2})$/.exec(phone);
  return m ? `+998 ${m[1]} ${m[2]}-${m[3]}-${m[4]}` : phone;
}

export const todayIso = () => format(new Date(), "yyyy-MM-dd");

export const initials = (name) =>
  name
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? "")
    .join("");
