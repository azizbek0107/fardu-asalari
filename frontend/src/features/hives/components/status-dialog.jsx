import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { todayIso } from "@/lib/format";
import { HIVE_STATUS } from "@/lib/labels";
import { useApiMutation } from "@/lib/query";
import { zDate, zText } from "@/lib/zod";

const schema = z.object({ status: z.enum(Object.keys(HIVE_STATUS)), on: zDate, note: zText(2000) });

export function StatusDialog({ open, onOpenChange, hive }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={`Holat: uya ${hive.code}`}>
      {open && <StatusForm hive={hive} onDone={() => onOpenChange(false)} />}
    </Dialog>
  );
}

function StatusForm({ hive, onDone }) {
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: { status: hive.status === "ACTIVE" ? "SOLD" : "ACTIVE", on: todayIso(), note: "" },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: (v) => api.post(`/hives/${hive.id}/status`, v),
    success: "Holat o‘zgardi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <Field label="Yangi holat" error={errors.status?.message}>
        <Select data-autofocus {...form.register("status")}>
          {Object.entries(HIVE_STATUS)
            .filter(([v]) => v !== hive.status)
            .map(([v, { label }]) => (
              <option key={v} value={v}>
                {label}
              </option>
            ))}
        </Select>
      </Field>
      <Field label="Sana" error={errors.on?.message}>
        <Input type="date" max={todayIso()} {...form.register("on")} />
      </Field>
      <Field label="Izoh" error={errors.note?.message}>
        <Input placeholder="Kimga sotildi, nima sababdan..." {...form.register("note")} />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}
