export const HIVE_STATUS = {
  ACTIVE: { label: "Faol", tone: "success" },
  QUEENLESS: { label: "Onasiz", tone: "warning" },
  SWARMED: { label: "To‘dalanib ketgan", tone: "neutral" },
  SOLD: { label: "Sotilgan", tone: "info" },
  DEAD: { label: "Nobud bo‘lgan", tone: "danger" },
  MERGED: { label: "Qo‘shilgan", tone: "neutral" },
};

export const HIVE_TYPE = {
  DADANT: "Dadan",
  LANGSTROTH: "Langstrot",
  RUTA: "Rut",
  LAYENS: "Layens (yotiq)",
  NUCLEUS: "Nukleus / otvodka",
  OTHER: "Boshqa",
};

export const HIVE_ATTENTION = {
  OVERDUE: "Ko‘rik kechikkan",
  WEAK: "Kuchsiz oilalar",
  UNDER_TREATMENT: "Davolanmoqda",
  OLD_QUEEN: "Ona arisi qari",
};

export const TEMPER = { CALM: "Yuvosh", NORMAL: "O‘rtacha", AGGRESSIVE: "Jahldor" };

export const DISEASE = {
  NONE: "Yo‘q",
  VARROA: "Varroatoz",
  NOSEMA: "Nozematoz",
  AMERICAN_FOULBROOD: "Amerika chirishi",
  EUROPEAN_FOULBROOD: "Yevropa chirishi",
  CHALKBROOD: "Askosferoz",
  WAX_MOTH: "Mum kuyasi",
  OTHER: "Boshqa",
};

export const PRODUCT_CATEGORY = {
  HONEY: "Asal",
  COMB_HONEY: "Mumli asal",
  WAX: "Mum",
  PROPOLIS: "Propolis",
  POLLEN: "Gulchang",
  BEE_BREAD: "Perga",
  ROYAL_JELLY: "Ona suti",
  BEE_PACKAGE: "Ari paketi",
  QUEEN: "Ona ari",
  OTHER: "Boshqa",
};

export const UNIT = { KG: "kg", G: "g", L: "l", PIECE: "dona" };

export const PRODUCT_MOVEMENT = {
  HARVEST: "Hosil",
  HARVEST_VOID: "Hosil bekor qilindi",
  SALE: "Sotuv",
  SALE_CANCEL: "Sotuv bekor qilindi",
  ADJUSTMENT: "Inventarizatsiya",
  WRITE_OFF: "Hisobdan chiqarish",
};

export const CUSTOMER_KIND = {
  RETAIL: "Chakana",
  WHOLESALE: "Ulgurji",
  SHOP: "Do‘kon",
  RESELLER: "Vositachi",
};

export const CUSTOMER_STATUS = {
  ACTIVE: { label: "Faol", tone: "success" },
  BLOCKED: { label: "Nasiya yopiq", tone: "danger" },
};

export const SALE_STATUS = {
  COMPLETED: { label: "Sotilgan", tone: "success" },
  CANCELLED: { label: "Bekor qilingan", tone: "neutral" },
};

export const PURPOSE = {
  SALE: "Sotuv",
  SERVICE: "Xizmat (changlatish, ijara)",
  OTHER: "Boshqa",
};

export const EXPENSE_CATEGORY = {
  FEED: "Oziqa (shakar, kandi)",
  MEDICINE: "Dori-darmon",
  EQUIPMENT: "Uya va jihozlar",
  PACKAGING: "Idish va yorliq",
  TRANSPORT: "Ko‘chirish / transport",
  SALARY: "Ish haqi",
  RENT: "Yer ijarasi",
  UTILITIES: "Kommunal",
  QUEENS: "Ona ari, ari paketi",
  MARKETING: "Reklama",
  TAX: "Soliq",
  OTHER: "Boshqa",
};

export const MOVEMENT_TYPE = {
  PURCHASE: "Kirim",
  SALE: "Chiqim / sarf",
  WRITE_OFF: "Hisobdan chiqarish",
  ADJUSTMENT: "Inventarizatsiya",
};

export const EMPLOYMENT_STATUS = {
  ACTIVE: { label: "Ishlayapti", tone: "success" },
  ON_LEAVE: { label: "Ta’tilda", tone: "warning" },
  TERMINATED: { label: "Bo‘shagan", tone: "neutral" },
};

export const SALARY_TYPE = {
  MONTHLY: "Oylik",
  HOURLY: "Soatbay",
  PER_DAY: "Kunbay",
  PERCENT: "Hosildan foiz",
};

export const GROUP_BY = { day: "Kunlik", week: "Haftalik", month: "Oylik", year: "Yillik" };

export const WEEKDAYS = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"];

export const WEEKDAYS_SHORT = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"];

export const weekdayName = (iso) => WEEKDAYS[iso - 1] ?? "";

/** "2.500" kg -> "2,5 kg" */
export const unitLabel = (unit) => UNIT[unit] ?? unit;
