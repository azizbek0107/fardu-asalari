import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input, Select, Textarea } from "@/components/ui/inputs";
import { useBranchId } from "@/features/auth/hooks";
import { HivePicker } from "@/features/hives/components/hive-picker";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { todayIso } from "@/lib/format";
import { DISEASE, TEMPER } from "@/lib/labels";
import { useApiMutation } from "@/lib/query";
import { zDate, zInt, zText } from "@/lib/zod";

const FEED = /^(\d{1,6}([.,]\d{1,3})?)?$/;

const schema = z.object({
  inspected_on: zDate,
  queen_seen: z.boolean(),
  eggs_seen: z.boolean(),
  queen_cells: zInt(0, 100),
  brood_frames: zInt(0, 40),
  honey_frames: zInt(0, 40),
  strength: zInt(1, 10),
  temper: z.enum(Object.keys(TEMPER)),
  disease: z.enum(Object.keys(DISEASE)),
  feed_kg: z
    .string()
    .trim()
    .refine((v) => FEED.test(v), "Miqdor noto‘g‘ri")
    .transform((v) => (v ? v.replace(",", ".") : null)),
  weather: zText(80),
  notes: zText(2000),
  next_action: zText(300),
  queenless: z.boolean(),
});

/** Opened from a hive (fixed) or from the journal (choose the hive). */
export function InspectionDialog({ open, onOpenChange, hive }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={hive ? `Ko‘rik: uya ${hive.code}` : "Uya ko‘rigi"} wide>
      {open && <InspectionForm hive={hive} onDone={() => onOpenChange(false)} />}
    </Dialog>
  );
}

function InspectionForm({ hive, onDone }) {
  const branchId = useBranchId();
  const [hiveId, setHiveId] = useState(hive?.id ?? "");
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      inspected_on: todayIso(),
      queen_seen: true,
      eggs_seen: true,
      queen_cells: "0",
      brood_frames: "",
      honey_frames: "",
      strength: String(hive?.strength ?? 5),
      temper: hive?.temper ?? "NORMAL",
      disease: "NONE",
      feed_kg: "",
      weather: "",
      notes: "",
      next_action: "",
      queenless: hive?.status === "QUEENLESS",
    },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ queenless, ...v }) =>
      api.post("/inspections", {
        ...v,
        hive_id: hiveId,
        set_status: queenless ? "QUEENLESS" : hive?.status === "QUEENLESS" || !hive ? "ACTIVE" : null,
      }),
    success: "Ko‘rik yozildi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form
      noValidate
      className="grid gap-4 sm:grid-cols-3"
      onSubmit={form.handleSubmit((v) =>
        hiveId ? save.mutate(v) : form.setError("root", { message: "Uyani tanlang" }),
      )}
    >
      <div className="empty:hidden sm:col-span-3">
        <FormError message={errors.root?.message} />
      </div>
      {!hive && (
        <Field label="Uya" required className="sm:col-span-2">
          <HivePicker data-autofocus value={hiveId} onChange={setHiveId} branchId={branchId} />
        </Field>
      )}
      <Field label="Sana" error={errors.inspected_on?.message} required>
        <Input type="date" max={todayIso()} {...form.register("inspected_on")} />
      </Field>
      <fieldset className="flex flex-wrap items-center gap-x-6 gap-y-2 sm:col-span-3">
        <legend className="sr-only">Ona ari</legend>
        <Checkbox label="Ona ari ko‘rindi" {...form.register("queen_seen")} />
        <Checkbox label="Tuxum ko‘rindi" {...form.register("eggs_seen")} />
        <Checkbox label="Oila onasiz" {...form.register("queenless")} />
      </fieldset>
      <Field label="Qurtli ramkalar" error={errors.brood_frames?.message} required>
        <Input data-autofocus={hive ? true : undefined} inputMode="numeric" {...form.register("brood_frames")} />
      </Field>
      <Field label="Asalli ramkalar" error={errors.honey_frames?.message} required>
        <Input inputMode="numeric" {...form.register("honey_frames")} />
      </Field>
      <Field label="Ona ari kataklari" error={errors.queen_cells?.message} hint="To‘dalanish belgisi">
        <Input inputMode="numeric" {...form.register("queen_cells")} />
      </Field>
      <Field label="Oila kuchi (1–10)" error={errors.strength?.message} required>
        <Input inputMode="numeric" {...form.register("strength")} />
      </Field>
      <Field label="Fe’li" error={errors.temper?.message}>
        <Select {...form.register("temper")}>
          {Object.entries(TEMPER).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Kasallik belgisi" error={errors.disease?.message}>
        <Select {...form.register("disease")}>
          {Object.entries(DISEASE).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Berilgan oziqa, kg" error={errors.feed_kg?.message}>
        <Input inputMode="decimal" {...form.register("feed_kg")} />
      </Field>
      <Field label="Ob-havo" error={errors.weather?.message} className="sm:col-span-2">
        <Input placeholder="Quyoshli, +24°" {...form.register("weather")} />
      </Field>
      <Field label="Kuzatuvlar" error={errors.notes?.message} className="sm:col-span-3">
        <Textarea rows={2} {...form.register("notes")} />
      </Field>
      <Field label="Keyingi ish" error={errors.next_action?.message} className="sm:col-span-2">
        <Input placeholder="Magazin qo‘yish, ona ari almashtirish..." {...form.register("next_action")} />
      </Field>
      <div className="flex items-end justify-end">
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}
