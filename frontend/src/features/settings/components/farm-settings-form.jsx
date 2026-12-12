import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { LoadingRows } from "@/components/common/states";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Checkbox, Input } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { useApi, useApiMutation } from "@/lib/query";
import { zInt, zName, zOptionalPhone, zText } from "@/lib/zod";

const schema = z.object({
  farm_name: zName,
  phone: zOptionalPhone,
  address: zText(200),
  receipt_footer: zText(200),
  inspection_interval_days: zInt(1, 60),
  weak_strength: zInt(1, 10),
  default_withdrawal_days: zInt(0, 180),
  debt_reminder_days: zInt(1, 90),
  allow_sale_on_credit: z.boolean(),
});

function SettingsForm({ settings }) {
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      farm_name: settings.farm_name,
      phone: settings.phone ?? "",
      address: settings.address,
      receipt_footer: settings.receipt_footer,
      inspection_interval_days: String(settings.inspection_interval_days),
      weak_strength: String(settings.weak_strength),
      default_withdrawal_days: String(settings.default_withdrawal_days),
      debt_reminder_days: String(settings.debt_reminder_days),
      allow_sale_on_credit: settings.allow_sale_on_credit,
    },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: (v) => api.put("/settings", { ...v, currency: settings.currency }),
    success: "Sozlamalar saqlandi",
    silent: true,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <Card>
        <CardHeader title="Ferma" hint="Chekda va saytda ko‘rinadi" />
        <CardBody className="grid gap-4 sm:grid-cols-2">
          <Field label="Nomi" error={errors.farm_name?.message} required>
            <Input {...form.register("farm_name")} />
          </Field>
          <Field label="Telefon" error={errors.phone?.message}>
            <Input type="tel" {...form.register("phone")} />
          </Field>
          <Field label="Manzil" error={errors.address?.message}>
            <Input {...form.register("address")} />
          </Field>
          <Field label="Chek pastidagi matn" error={errors.receipt_footer?.message}>
            <Input {...form.register("receipt_footer")} />
          </Field>
        </CardBody>
      </Card>
      <Card>
        <CardHeader title="Paseka qoidalari" />
        <CardBody className="grid gap-4 sm:grid-cols-3">
          <Field label="Ko‘rik oralig‘i, kun" error={errors.inspection_interval_days?.message} hint="Oshsa “kechikdi” deb ko‘rsatiladi">
            <Input inputMode="numeric" {...form.register("inspection_interval_days")} />
          </Field>
          <Field label="Kuchsiz oila chegarasi (1–10)" error={errors.weak_strength?.message}>
            <Input inputMode="numeric" {...form.register("weak_strength")} />
          </Field>
          <Field label="Davolashdan keyin asal olinmaydi, kun" error={errors.default_withdrawal_days?.message} hint="Forma bo‘sh qolsa">
            <Input inputMode="numeric" {...form.register("default_withdrawal_days")} />
          </Field>
        </CardBody>
      </Card>
      <Card>
        <CardHeader title="Savdo" />
        <CardBody className="grid gap-4 sm:grid-cols-2">
          <Checkbox label="Nasiyaga sotishga ruxsat" {...form.register("allow_sale_on_credit")} />
          <Field label="Nasiya necha kundan keyin eslatiladi" error={errors.debt_reminder_days?.message}>
            <Input inputMode="numeric" {...form.register("debt_reminder_days")} />
          </Field>
        </CardBody>
      </Card>
      <Button type="submit" loading={save.isPending}>
        Saqlash
      </Button>
    </form>
  );
}

export function FarmSettingsForm() {
  const { data } = useApi("/settings");
  return data ? <SettingsForm settings={data} /> : <LoadingRows />;
}
