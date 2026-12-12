import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { PERMISSIONS } from "@/constants/permissions";
import { formatAmount, formatMoney, formatPhone, formatQuantity, initials } from "@/lib/format";
import { exceeds, fromMinor, isPositive, subtract, toMinor, trimZeros } from "@/lib/money";
import { cleanParams } from "@/lib/utils";
import { normalizePhone, zInt, zMoney, zOptionalInt, zPhone, zPositiveMoney, zQuantity } from "@/lib/zod";

const NB = " ";

describe("money", () => {
  it("is exact where floats are not", () => {
    expect(subtract("0.30", "0.10")).toBe("0.20");
    expect(subtract("999999999999.99", "0.01")).toBe("999999999999.98");
    expect(subtract("1.00", "2.50")).toBe("-1.50");
    expect(fromMinor(toMinor("-12.05"))).toBe("-12.05");
  });
  it("compares decimal strings by value, not by text", () => {
    expect(exceeds("100", "99.99")).toBe(true);
    expect(exceeds("9", "10")).toBe(false);
    expect(exceeds("10.00", "10")).toBe(false);
    expect(isPositive("0.00")).toBe(false);
    expect(isPositive("-5")).toBe(false);
  });
  it("trims only whole amounts", () => {
    expect(trimZeros("300000.00")).toBe("300000");
    expect(trimZeros("0.50")).toBe("0.50");
    expect(trimZeros("100")).toBe("100");
  });
});

describe("format", () => {
  it("groups thousands without rounding", () => {
    expect(formatAmount("1234567.00")).toBe(`1${NB}234${NB}567`);
    expect(formatAmount("100000.5")).toBe(`100${NB}000,50`);
    expect(formatAmount("-1500.00")).toBe(`−1${NB}500`);
    expect(formatAmount("99999999999999.99")).toContain(",99");
    expect(formatMoney(null)).toBe("—");
  });
  it("formats the rest", () => {
    expect(formatPhone("+998901234567")).toBe("+998 90 123-45-67");
    expect(formatPhone("+12025550123")).toBe("+12025550123");
    expect(formatQuantity("2.500")).toBe("2,5");
    expect(formatQuantity("10.000")).toBe("10");
    expect(formatQuantity("100")).toBe("100");
    expect(initials("Ali Valiyev Karimovich")).toBe("AV");
  });
});

describe("validation mirrors the backend", () => {
  it.each(["+998901234567", "998901234567", "901234567", "90 123 45 67", "+998 (90) 123-45-67"])("phone %s", (v) => {
    expect(normalizePhone(v)).toBe("+998901234567");
  });
  it.each(["", "12345", "+99890123456", "abc"])("rejects phone %s", (v) => {
    expect(zPhone.safeParse(v).success).toBe(false);
  });
  it.each([
    ["350 000", "350000"],
    [`350${NB}000`, "350000"],
    ["10,5", "10.5"],
    ["0", "0"],
  ])("money %s", (input, output) => expect(zMoney.parse(input)).toBe(output));
  it.each(["", "-1", "1.001", "abc", "1e5", "1 000 000 000 000 000"])("rejects money %s", (v) =>
    expect(zMoney.safeParse(v).success).toBe(false),
  );
  it("positive money", () => expect(zPositiveMoney.safeParse("0.00").success).toBe(false));
  it("integers", () => {
    expect(zInt(1, 10).parse("5")).toBe(5);
    expect(zInt(1, 10).safeParse("11").success).toBe(false);
    expect(zInt(1, 10).safeParse("2.5").success).toBe(false);
    expect(zOptionalInt(1, 10).parse("")).toBeNull();
    expect(zQuantity.safeParse("1.2345").success).toBe(false);
  });
});

describe("api contract", () => {
  it("drops empty query parameters", () => {
    expect(cleanParams({ a: "", b: undefined, c: null, d: false, e: 0, f: "x" })).toEqual({ e: 0, f: "x" });
  });
  it("knows exactly the permissions the backend defines", () => {
    const source = readFileSync(path.resolve(import.meta.dirname, "../../../backend/app/core/permissions.py"), "utf8");
    const backend = [...source.matchAll(/^ {4}[A-Z_]+ = "([a-z.]+)"$/gm)].map((m) => m[1]);
    expect([...PERMISSIONS].sort()).toEqual(backend.sort());
  });
});
