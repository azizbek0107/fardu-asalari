import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { CUSTOMER_KIND, CUSTOMER_STATUS } from "@/lib/labels";
import { useApiMutation } from "@/lib/query";
import { PHONE_HINT, zName, zPhone, zText } from "@/lib/zod";

const schema = z.object({
  full_name: zName,
  phone: zPhone,
  kind: z.enum(Object.keys(CUSTOMER_KIND)),
  company: zText(120),
  address: zText(200),
  notes: zText(2000),
  status: z.enum(Object.keys(CUSTOMER_STATUS)),
});

export function CustomerFormDialog({ open, onOpenChange, customer, onSaved }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={customer ? "Mijozni tahrirlash" : "Yangi mijoz"} wide>
      {open && (
        <CustomerForm
          customer={customer}
          onDone={(c) => {
            onOpenChange(false);
            onSaved?.(c);
          }}
        />
      )}
    </Dialog>
  );
}

function CustomerForm({ customer, onDone }) {
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      full_name: customer?.full_name ?? "",
      phone: customer?.phone ?? "",
      kind: customer?.kind ?? "RETAIL",
      company: customer?.company ?? "",
      address: customer?.address ?? "",
      notes: customer?.notes ?? "",
      status: customer?.status ?? "ACTIVE",
    },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ status, ...v }) =>
      customer ? api.patch(`/customers/${customer.id}`, { ...v, status }) : api.post("/customers", v),
    success: "Mijoz saqlandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => {
      if (e.code === "phone_taken") form.setError("phone", { message: e.message });
      else applyApiError(e, form.setError, Object.keys(schema.shape));
    },
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      <Field label="F.I.Sh." error={errors.full_name?.message} required>
        <Input data-autofocus autoComplete="off" {...form.register("full_name")} />
      </Field>
      <Field label="Telefon" error={errors.phone?.message} hint={PHONE_HINT} required>
        <Input type="tel" autoComplete="off" {...form.register("phone")} />
      </Field>
      <Field label="Turi" error={errors.kind?.message} hint="Ulgurji va do‘konga ulgurji narx qo‘llanadi">
        <Select {...form.register("kind")}>
          {Object.entries(CUSTOMER_KIND).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Tashkilot / do‘kon" error={errors.company?.message}>
        <Input {...form.register("company")} />
      </Field>
      <Field label="Manzil" error={errors.address?.message} className="sm:col-span-2">
        <Input {...form.register("address")} />
      </Field>
      <Field label="Izoh" error={errors.notes?.message} className="sm:col-span-2">
        <Textarea rows={2} {...form.register("notes")} />
      </Field>
      <div className="flex items-end justify-between gap-3 sm:col-span-2">
        {customer ? (
          <Field label="Nasiya" error={errors.status?.message}>
            <Select {...form.register("status")}>
              <option value="ACTIVE">Ruxsat</option>
              <option value="BLOCKED">Yopiq</option>
            </Select>
          </Field>
        ) : (
          <span />
        )}
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}
