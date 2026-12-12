import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input, Select, Textarea } from "@/components/ui/inputs";
import { useBranches, useBranchId } from "@/features/auth/hooks";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { todayIso } from "@/lib/format";
import { HIVE_TYPE, TEMPER } from "@/lib/labels";
import { useApiMutation } from "@/lib/query";
import { zInt, zOptionalDate, zOptionalId, zOptionalInt, zText } from "@/lib/zod";

const schema = z.object({
  code: z
    .string()
    .trim()
    .min(1, "Uya raqamini kiriting")
    .max(20, "Ko‘pi bilan 20 belgi")
    .regex(/^[A-Za-z0-9][A-Za-z0-9\-_/]*$/, "Faqat harf, raqam, - _ /"),
  branch_id: zOptionalId,
  hive_type: z.enum(Object.keys(HIVE_TYPE)),
  breed: zText(120),
  queen_year: zOptionalInt(2000, 2100),
  queen_marked: z.boolean(),
  frames: zInt(0, 40),
  supers: zInt(0, 6),
  strength: zInt(1, 10),
  temper: z.enum(Object.keys(TEMPER)),
  origin: zText(120),
  installed_on: zOptionalDate,
  notes: zText(2000),
});

export function HiveFormDialog({ open, onOpenChange, hive, onSaved }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={hive ? `Uya ${hive.code}` : "Yangi ari oilasi"} wide>
      {open && (
        <HiveForm
          hive={hive}
          onDone={(h) => {
            onOpenChange(false);
            onSaved?.(h);
          }}
        />
      )}
    </Dialog>
  );
}

function HiveForm({ hive, onDone }) {
  const branchId = useBranchId();
  const { data: branches } = useBranches();
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      code: hive?.code ?? "",
      branch_id: hive?.branch_id ?? branchId ?? "",
      hive_type: hive?.hive_type ?? "DADANT",
      breed: hive?.breed ?? "",
      queen_year: hive?.queen_year ? String(hive.queen_year) : String(new Date().getFullYear()),
      queen_marked: hive?.queen_marked ?? false,
      frames: String(hive?.frames ?? 10),
      supers: String(hive?.supers ?? 0),
      strength: String(hive?.strength ?? 5),
      temper: hive?.temper ?? "NORMAL",
      origin: hive?.origin ?? "",
      installed_on: hive?.installed_on ?? todayIso(),
      notes: hive?.notes ?? "",
    },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ installed_on, ...v }) => (hive ? api.patch(`/hives/${hive.id}`, v) : api.post("/hives", { ...v, installed_on })),
    success: "Saqlandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-3" noValidate>
      <div className="empty:hidden sm:col-span-3">
        <FormError message={errors.root?.message} />
      </div>
      <Field label="Uya raqami" error={errors.code?.message} hint="Qutiga yozilgan, masalan A-017" required>
        <Input data-autofocus autoComplete="off" {...form.register("code")} />
      </Field>
      <Field label="Paseka" error={errors.branch_id?.message}>
        <Select {...form.register("branch_id")}>
          <option value="">Tanlang</option>
          {branches?.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Uya turi" error={errors.hive_type?.message}>
        <Select {...form.register("hive_type")}>
          {Object.entries(HIVE_TYPE).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Ari zoti" error={errors.breed?.message} hint="Karpat, Karnika, mahalliy...">
        <Input {...form.register("breed")} />
      </Field>
      <Field label="Ona ari yili" error={errors.queen_year?.message}>
        <Input inputMode="numeric" {...form.register("queen_year")} />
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
      <Field label="Ramkalar" error={errors.frames?.message}>
        <Input inputMode="numeric" {...form.register("frames")} />
      </Field>
      <Field label="Magazin / korpus" error={errors.supers?.message}>
        <Input inputMode="numeric" {...form.register("supers")} />
      </Field>
      <Field label="Kuchi (1–10)" error={errors.strength?.message}>
        <Input inputMode="numeric" {...form.register("strength")} />
      </Field>
      <Field label="Kelib chiqishi" error={errors.origin?.message} hint="Sotib olingan, bo‘lingan, to‘da" className="sm:col-span-2">
        <Input {...form.register("origin")} />
      </Field>
      {!hive && (
        <Field label="O‘rnatilgan sana" error={errors.installed_on?.message}>
          <Input type="date" max={todayIso()} {...form.register("installed_on")} />
        </Field>
      )}
      <Field label="Izoh" error={errors.notes?.message} className="sm:col-span-3">
        <Textarea rows={2} {...form.register("notes")} />
      </Field>
      <div className="flex items-center justify-between sm:col-span-3">
        <Checkbox label="Ona ari belgilangan" {...form.register("queen_marked")} />
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}
