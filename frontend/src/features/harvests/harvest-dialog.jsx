import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/inputs";
import { useBranches, useBranchId } from "@/features/auth/hooks";
import { HivePicker } from "@/features/hives/components/hive-picker";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { todayIso } from "@/lib/format";
import { unitLabel } from "@/lib/labels";
import { useApi, useApiMutation } from "@/lib/query";
import { zDate, zId, zOptionalInt, zQuantity, zText } from "@/lib/zod";

const schema = z.object({
  product_id: zId,
  harvested_on: zDate,
  quantity: zQuantity.refine((v) => /[1-9]/.test(v), "Miqdor noldan katta bo‘lsin"),
  moisture: z
    .string()
    .trim()
    .transform((v) => v.replace(",", "."))
    .refine((v) => v === "" || (/^\d{1,2}(\.\d{1,2})?$/.test(v) && +v >= 10 && +v <= 30), "10–30 oralig‘ida")
    .transform((v) => v || null),
  frames: zOptionalInt(1, 400),
  note: zText(500),
});

/** From one hive (`hive`) or pooled from a whole apiary. */
export function HarvestDialog({ open, onOpenChange, hive }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={hive ? `Hosil: uya ${hive.code}` : "Hosilni qayd etish"}>
      {open && <HarvestForm hive={hive} onDone={() => onOpenChange(false)} />}
    </Dialog>
  );
}

function HarvestForm({ hive, onDone }) {
  const branchId = useBranchId();
  const { data: branches } = useBranches();
  const { data: products } = useApi("/products", { active_only: true });
  const [source, setSource] = useState(hive ? hive.id : "");
  const [branch, setBranch] = useState(branchId ?? "");
  const honey = products?.find((p) => p.category === "HONEY");
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: { product_id: "", harvested_on: todayIso(), quantity: "", moisture: "", frames: "", note: "" },
  });
  const { errors } = form.formState;
  useEffect(() => {
    if (honey && !form.getValues("product_id")) form.setValue("product_id", honey.id);
  }, [honey, form]);
  const productId = form.watch("product_id");
  const unit = products?.find((p) => p.id === productId)?.unit;
  const save = useApiMutation({
    fn: (v) =>
      api.post("/harvests", {
        ...v,
        hive_id: source || null,
        branch_id: source ? null : branch || null,
      }),
    success: "Hosil omborga qo‘shildi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form
      noValidate
      className="grid gap-4 sm:grid-cols-2"
      onSubmit={form.handleSubmit((v) => save.mutate(v))}
    >
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      {!hive && (
        <>
          <Field label="Qaysi uyadan" hint="Bo‘sh qolsa: butun paseka bo‘yicha umumiy">
            <HivePicker value={source} onChange={setSource} branchId={branch || undefined} allowEmpty="Butun paseka" />
          </Field>
          <Field label="Paseka">
            <Select value={branch} onChange={(e) => setBranch(e.target.value)} disabled={!!source}>
              <option value="">Tanlang</option>
              {branches?.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                </option>
              ))}
            </Select>
          </Field>
        </>
      )}
      <Field label="Mahsulot" error={errors.product_id?.message} required>
        <Select {...form.register("product_id")}>
          <option value="">Tanlang</option>
          {products?.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Sana" error={errors.harvested_on?.message} required>
        <Input type="date" max={todayIso()} {...form.register("harvested_on")} />
      </Field>
      <Field label={`Miqdor${unit ? `, ${unitLabel(unit)}` : ""}`} error={errors.quantity?.message} required>
        <Input data-autofocus inputMode="decimal" autoComplete="off" {...form.register("quantity")} />
      </Field>
      <Field label="Namlik, %" error={errors.moisture?.message} hint="Yetuk asal: 17–20%">
        <Input inputMode="decimal" {...form.register("moisture")} />
      </Field>
      <Field label="Olingan ramkalar" error={errors.frames?.message}>
        <Input inputMode="numeric" {...form.register("frames")} />
      </Field>
      <Field label="Izoh" error={errors.note?.message}>
        <Input placeholder="Paxta guli, akatsiya..." {...form.register("note")} />
      </Field>
      <div className="flex justify-end sm:col-span-2">
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}
