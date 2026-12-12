import { z } from "zod";

export const PHONE_HINT = "+998 90 123-45-67";

/** Same rule as the backend (app/shared/types.py); the backend stays authoritative. */
export function normalizePhone(value) {
  let digits = value.replace(/[\s\-().]/g, "");
  if (/^\d{9}$/.test(digits)) digits = `+998${digits}`;
  else if (/^998\d{9}$/.test(digits)) digits = `+${digits}`;
  if (!/^\+[1-9]\d{7,14}$/.test(digits)) return null;
  if (digits.startsWith("+998") && digits.length !== 13) return null;
  return digits;
}

const normalizeMoney = (value) => value.replace(/\s/g, "").replace(",", ".");

const MONEY = /^\d{1,12}(\.\d{1,2})?$/;

export const zName = z.string().trim().min(2, "Kamida 2 belgi").max(120, "Ko‘pi bilan 120 belgi");

export const zText = (max) => z.string().trim().max(max, `Ko‘pi bilan ${max} belgi`);

export const zReason = z.string().trim().min(3, "Sababni yozing").max(500, "Ko‘pi bilan 500 belgi");

export const zPhone = z
  .string()
  .refine((v) => normalizePhone(v) !== null, `Telefon noto‘g‘ri. Masalan: ${PHONE_HINT}`)
  .transform((v) => normalizePhone(v) ?? v);

export const zOptionalPhone = z
  .string()
  .refine((v) => v.trim() === "" || normalizePhone(v) !== null, "Telefon noto‘g‘ri")
  .transform((v) => (v.trim() === "" ? null : normalizePhone(v)));

export const zOptionalEmail = z
  .string()
  .trim()
  .refine((v) => v === "" || z.email().safeParse(v).success, "Email noto‘g‘ri")
  .transform((v) => v || null);

/** Money stays a decimal string from the input to the API: no floats. */
export const zMoney = z
  .string()
  .transform(normalizeMoney)
  .refine((v) => MONEY.test(v), "Summa noto‘g‘ri");

export const zPositiveMoney = zMoney.refine((v) => /[1-9]/.test(v), "Summa noldan katta bo‘lsin");

export const zOptionalMoney = z
  .string()
  .transform(normalizeMoney)
  .refine((v) => v === "" || MONEY.test(v), "Summa noto‘g‘ri");

export const zQuantity = z
  .string()
  .transform(normalizeMoney)
  .refine((v) => /^\d{1,9}(\.\d{1,3})?$/.test(v), "Miqdor noto‘g‘ri");

export const zDate = z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Sanani tanlang");

export const zOptionalDate = z
  .string()
  .refine((v) => v === "" || /^\d{4}-\d{2}-\d{2}$/.test(v), "Sana noto‘g‘ri")
  .transform((v) => v || null);

export const zTime = z.string().regex(/^\d{2}:\d{2}/, "Vaqtni kiriting");

export const zInt = (min, max) =>
  z
    .string()
    .trim()
    .refine((v) => /^\d+$/.test(v) && Number(v) >= min && Number(v) <= max, `${min} dan ${max} gacha butun son`)
    .transform(Number);

export const zOptionalInt = (min, max) =>
  z
    .string()
    .trim()
    .refine((v) => v === "" || (/^\d+$/.test(v) && Number(v) >= min && Number(v) <= max), `${min}–${max} oralig‘ida`)
    .transform((v) => (v === "" ? null : Number(v)));

export const zId = z.string().min(1, "Tanlang");

export const zOptionalId = z.string().transform((v) => v || null);

export const zPassword = z.string().min(10, "Kamida 10 belgi").max(128, "Ko‘pi bilan 128 belgi");
