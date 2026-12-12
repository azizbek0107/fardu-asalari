/** Exact arithmetic on decimal strings, in minor units. */
export function toMinor(value) {
  const negative = value.startsWith("-");
  const [whole = "0", fraction = ""] = value.replace("-", "").split(".");
  const minor = BigInt(whole || "0") * 100n + BigInt(fraction.padEnd(2, "0").slice(0, 2));
  return negative ? -minor : minor;
}

export function fromMinor(value) {
  const abs = value < 0n ? -value : value;
  return `${value < 0n ? "-" : ""}${abs / 100n}.${String(abs % 100n).padStart(2, "0")}`;
}

export const subtract = (a, b) => fromMinor(toMinor(a) - toMinor(b));

export const isPositive = (a) => toMinor(a) > 0n;

export const exceeds = (a, b) => toMinor(a) > toMinor(b);

/** "300000.00" -> "300000": a tidier default in inputs. */
export const trimZeros = (a) => a.replace(/\.00?$/, "");
