import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input, Select, Textarea } from "@/components/ui/inputs";
import { useBranchId } from "@/features/auth/hooks";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { todayIso } from "@/lib/format";
import { DISEASE } from "@/lib/labels";
import { useApi, useApiMutation } from "@/lib/query";
import { zDate, zOptionalInt, zText } from "@/lib/zod";

const schema = z.object({
  treated_on: zDate,
  disease: z.enum(Object.keys(DISEASE)).refine((v) => v !== "NONE", "Kasallikni tanlang"),
  medicine: z.string().trim().min(2, "Dori nomini yozing").max(120, "Ko‘pi bilan 120 belgi"),
  dose: zText(120),
  withdrawal_days: zOptionalInt(0, 180),
  notes: zText(1000),
});

/** One hive, or a whole apiary at once (varroa treatments are done for every colony). */
export function TreatmentDialog({ open, onOpenChange, hive }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={hive ? `Davolash: uya ${hive.code}` : "Davolash"} wide>
      {open && <TreatmentForm hive={hive} onDone={() => onOpenChange(false)} />}
    </Dialog>
  );
}

function TreatmentForm({ hive, onDone }) {
  const branchId = useBranchId();
  const { data: refs } = useApi("/hives/refs", { branch_id: branchId }, { enabled: !hive });
  const { data: settings } = useApi("/settings", {}, { staleTime: 300_000 });
  const [chosen, setChosen] = useState(() => new Set(hive ? [hive.id] : []));
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: { treated_on: todayIso(), disease: "VARROA", medicine: "", dose: "", withdrawal_days: "", notes: "" },
  });
  const { errors } = form.formState;
  const toggle = (id) =>
    setChosen((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  const save = useApiMutation({
    fn: (v) => api.post("/treatments", { ...v, hive_ids: [...chosen] }),
    success: (rows) => `${rows.length} ta oila davolandi`,
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form
      noValidate
      className="grid gap-4 sm:grid-cols-2"
      onSubmit={form.handleSubmit((v) =>
        chosen.size ? save.mutate(v) : form.setError("root", { message: "Kamida bitta uyani belgilang" }),
      )}
    >
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      {!hive && (
        <fieldset className="sm:col-span-2">
          <legend className="mb-1.5 font-semibold">Uyalar</legend>
          <div className="flex items-center gap-3 pb-2">
            <Button size="sm" variant="outline" onClick={() => setChosen(new Set(refs?.map((h) => h.id)))}>
              Hammasini belgilash
            </Button>
            <span className="text-[13px] text-muted">{chosen.size} ta tanlandi</span>
          </div>
          <div className="grid max-h-40 grid-cols-3 gap-1 overflow-y-auto rounded-md border border-border p-2 sm:grid-cols-5">
            {refs?.map((h) => (
              <Checkbox key={h.id} label={h.code} checked={chosen.has(h.id)} onChange={() => toggle(h.id)} />
            ))}
          </div>
        </fieldset>
      )}
      <Field label="Sana" error={errors.treated_on?.message} required>
        <Input type="date" max={todayIso()} {...form.register("treated_on")} />
      </Field>
      <Field label="Kasallik" error={errors.disease?.message} required>
        <Select {...form.register("disease")}>
          {Object.entries(DISEASE)
            .filter(([v]) => v !== "NONE")
            .map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
        </Select>
      </Field>
      <Field label="Dori" error={errors.medicine?.message} required>
        <Input data-autofocus placeholder="Bipin, oksal kislota..." {...form.register("medicine")} />
      </Field>
      <Field label="Doza" error={errors.dose?.message}>
        <Input {...form.register("dose")} />
      </Field>
      <Field
        label="Asal olinmaydigan kunlar"
        error={errors.withdrawal_days?.message}
        hint={settings ? `Bo‘sh qolsa: ${settings.default_withdrawal_days} kun` : undefined}
      >
        <Input inputMode="numeric" {...form.register("withdrawal_days")} />
      </Field>
      <Field label="Izoh" error={errors.notes?.message} className="sm:col-span-2">
        <Textarea rows={2} {...form.register("notes")} />
      </Field>
      <div className="flex justify-end sm:col-span-2">
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}
