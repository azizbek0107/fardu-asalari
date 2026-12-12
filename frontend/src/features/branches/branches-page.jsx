import { zodResolver } from "@hookform/resolvers/zod";
import { Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { PageHeader } from "@/components/common/page";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { formatPhone } from "@/lib/format";
import { useApi, useApiMutation } from "@/lib/query";
import { zName, zOptionalPhone, zText } from "@/lib/zod";

const schema = z.object({ name: zName, address: zText(200), phone: zOptionalPhone, is_active: z.boolean() });

function BranchForm({ branch, onDone }) {
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      name: branch?.name ?? "",
      address: branch?.address ?? "",
      phone: branch?.phone ?? "",
      is_active: branch?.is_active ?? true,
    },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ is_active, ...v }) =>
      branch ? api.patch(`/branches/${branch.id}`, { ...v, is_active }) : api.post("/branches", v),
    success: "Paseka saqlandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <Field label="Nomi" error={errors.name?.message} required>
        <Input {...form.register("name")} />
      </Field>
      <Field label="Manzil" error={errors.address?.message}>
        <Input {...form.register("address")} />
      </Field>
      <Field label="Telefon" error={errors.phone?.message}>
        <Input type="tel" {...form.register("phone")} />
      </Field>
      <div className="flex items-center justify-between">
        {branch ? <Checkbox label="Faol" {...form.register("is_active")} /> : <span />}
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}

export function BranchesPage() {
  const [editing, setEditing] = useState(null);
  const query = useApi("/branches");
  const columns = [
    { header: "Nomi", cell: (b) => <span className="font-bold">{b.name}</span> },
    { header: "Manzil", secondary: true, cell: (b) => b.address || "—" },
    { header: "Telefon", secondary: true, cell: (b) => (b.phone ? formatPhone(b.phone) : "—") },
    {
      header: "Holat",
      cell: (b) => <Badge tone={b.is_active ? "success" : "neutral"}>{b.is_active ? "Faol" : "Yopilgan"}</Badge>,
    },
    {
      header: "Amallar",
      className: "w-12",
      cell: (b) => (
        <Button variant="ghost" size="icon" aria-label={`${b.name}: tahrirlash`} onClick={() => setEditing(b)}>
          <Pencil />
        </Button>
      ),
    },
  ];
  return (
    <>
      <PageHeader photo="branches.jpg" position="center 50%"
        title="Pasekalar"
        actions={
          <Button onClick={() => setEditing("new")}>
            <Plus aria-hidden /> Yangi paseka
          </Button>
        }
      />
      <Card>
        <DataTable label="Pasekalar" query={query} columns={columns} rowKey={(b) => b.id} empty="Paseka yo‘q" />
      </Card>
      <Dialog open={editing !== null} onOpenChange={(o) => !o && setEditing(null)} title="Paseka">
        {editing && <BranchForm branch={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />}
      </Dialog>
    </>
  );
}
