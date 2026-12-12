import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { useApi, useApiMutation } from "@/lib/query";

const KIND = {
  CASH: "Naqd",
  CARD: "Karta",
  BANK_TRANSFER: "Bank o‘tkazmasi",
  ONLINE: "Onlayn",
  OTHER: "Boshqa",
};

const schema = z.object({
  name: z.string().trim().min(2, "Kamida 2 belgi").max(60, "Ko‘pi bilan 60 belgi"),
  code: z
    .string()
    .trim()
    .toUpperCase()
    .regex(/^[A-Z][A-Z0-9_]{1,29}$/, "Lotin harflari, raqam va _"),
  kind: z.enum(["CASH", "CARD", "BANK_TRANSFER", "ONLINE", "OTHER"]),
});

export function PaymentMethods() {
  const query = useApi("/payment-methods");
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { name: "", code: "", kind: "ONLINE" } });
  const { errors } = form.formState;
  const create = useApiMutation({
    fn: (v) => api.post("/payment-methods", v),
    success: "To‘lov usuli qo‘shildi",
    silent: true,
    onSuccess: () => form.reset(),
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  const toggle = useApiMutation({
    fn: (m) => api.patch(`/payment-methods/${m.id}`, { is_active: !m.is_active }),
    success: "Saqlandi",
  });
  const columns = [
    { header: "Nomi", cell: (m) => <span className="font-semibold">{m.name}</span> },
    { header: "Turi", cell: (m) => KIND[m.kind] },
    {
      header: "Holat",
      cell: (m) => <Badge tone={m.is_active ? "success" : "neutral"}>{m.is_active ? "Faol" : "O‘chirilgan"}</Badge>,
    },
    {
      header: "Amallar",
      cell: (m) => (
        <Button size="sm" variant="outline" onClick={() => toggle.mutate(m)} disabled={toggle.isPending}>
          {m.is_active ? "O‘chirib qo‘yish" : "Yoqish"}
        </Button>
      ),
    },
  ];
  return (
    <Card>
      <CardHeader title="To‘lov usullari" />
      <DataTable label="To‘lov usullari" query={query} columns={columns} rowKey={(m) => m.id} empty="Yo‘q" />
      <CardBody className="border-t border-border">
        <form
          onSubmit={form.handleSubmit((v) => create.mutate(v))}
          className="grid items-start gap-3 sm:grid-cols-4"
          noValidate
        >
          <div className="empty:hidden sm:col-span-4">
            <FormError message={errors.root?.message} />
          </div>
          <Field label="Nomi" error={errors.name?.message}>
            <Input {...form.register("name")} />
          </Field>
          <Field label="Kodi" error={errors.code?.message}>
            <Input {...form.register("code")} />
          </Field>
          <Field label="Turi">
            <Select {...form.register("kind")}>
              {Object.entries(KIND).map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </Select>
          </Field>
          <Button type="submit" className="sm:mt-6.5" loading={create.isPending}>
            Qo‘shish
          </Button>
        </form>
      </CardBody>
    </Card>
  );
}
