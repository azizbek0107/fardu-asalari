import { zodResolver } from "@hookform/resolvers/zod";
import { Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { FilterBar, PageHeader } from "@/components/common/page";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input, Select, Textarea } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { usePaymentMethods } from "@/features/payments/hooks";
import { useFilters } from "@/hooks/use-filters";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { formatDate, formatMoney, todayIso } from "@/lib/format";
import { EXPENSE_CATEGORY } from "@/lib/labels";
import { useApi, useApiMutation } from "@/lib/query";
import { zDate, zId, zPositiveMoney, zReason, zText } from "@/lib/zod";

const schema = z.object({
  category: z.enum(Object.keys(EXPENSE_CATEGORY)),
  amount: zPositiveMoney,
  spent_on: zDate.refine((v) => v <= todayIso(), "Kelajak sanasi bo‘lmasin"),
  method_id: zId,
  description: zText(500),
});

function ExpenseForm({ onDone }) {
  const branchId = useBranchId();
  const { data: methods } = usePaymentMethods();
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: { category: "RENT", amount: "", spent_on: todayIso(), method_id: "", description: "" },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: (v) => api.post("/expenses", { ...v, branch_id: branchId ?? null }),
    success: "Xarajat kiritildi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      <Field label="Turi" error={errors.category?.message}>
        <Select {...form.register("category")}>
          {Object.entries(EXPENSE_CATEGORY).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Summa (so‘m)" error={errors.amount?.message} required>
        <Input inputMode="decimal" {...form.register("amount")} />
      </Field>
      <Field label="Sana" error={errors.spent_on?.message} required>
        <Input type="date" {...form.register("spent_on")} />
      </Field>
      <Field label="To‘lov usuli" error={errors.method_id?.message} required>
        <Select {...form.register("method_id")}>
          <option value="">Tanlang</option>
          {methods?.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Izoh" error={errors.description?.message} className="sm:col-span-2">
        <Textarea {...form.register("description")} />
      </Field>
      <div className="flex justify-end sm:col-span-2">
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}

const voidSchema = z.object({ reason: zReason });

function VoidForm({ expense, onDone }) {
  const form = useForm({ resolver: zodResolver(voidSchema), defaultValues: { reason: "" } });
  const save = useApiMutation({
    fn: (v) => api.post(`/expenses/${expense.id}/void`, v),
    success: "Xarajat bekor qilindi",
    onSuccess: onDone,
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <Field label="Sabab" error={form.formState.errors.reason?.message} required>
        <Textarea {...form.register("reason")} />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" variant="danger" loading={save.isPending}>
          Bekor qilish
        </Button>
      </div>
    </form>
  );
}

export function ExpensesPage() {
  const manage = useCan()("expenses.manage");
  const branchId = useBranchId();
  const [creating, setCreating] = useState(false);
  const [voiding, setVoiding] = useState(null);
  const { values, page, set, setPage } = useFilters(["category", "date_from", "date_to", "include_voided"]);
  const query = useApi("/expenses", { ...values, page, branch_id: branchId });
  const columns = [
    { header: "Sana", cell: (e) => <span className="tabular-nums">{formatDate(e.spent_on)}</span> },
    {
      header: "Turi",
      cell: (e) => (
        <div>
          <span className="font-semibold">{EXPENSE_CATEGORY[e.category]}</span>
          {e.description && <p className="max-w-80 truncate text-[13px] text-muted">{e.description}</p>}
        </div>
      ),
    },
    { header: "Usul", secondary: true, cell: (e) => e.method_name },
    {
      header: "Summa",
      numeric: true,
      cell: (e) => (
        <span className={e.voided_at ? "text-muted line-through" : "font-bold whitespace-nowrap"}>
          {formatMoney(e.amount)}
        </span>
      ),
    },
    {
      header: "Amallar",
      className: "w-36",
      cell: (e) =>
        e.voided_at ? (
          <Badge>{`Bekor: ${e.void_reason ?? ""}`}</Badge>
        ) : (
          manage && (
            <Button size="sm" variant="ghost" onClick={() => setVoiding(e)}>
              Bekor qilish
            </Button>
          )
        ),
    },
  ];
  return (
    <>
      <PageHeader
        title="Xarajatlar"
        actions={
          manage && (
            <Button onClick={() => setCreating(true)}>
              <Plus aria-hidden /> Xarajat kiritish
            </Button>
          )
        }
      />
      <FilterBar>
        <Select aria-label="Turi" value={values.category} onChange={(e) => set("category", e.target.value)}>
          <option value="">Barcha turlar</option>
          {Object.entries(EXPENSE_CATEGORY).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
        <Input
          type="date"
          aria-label="Sanadan"
          value={values.date_from}
          onChange={(e) => set("date_from", e.target.value)}
        />
        <Input
          type="date"
          aria-label="Sanagacha"
          value={values.date_to}
          onChange={(e) => set("date_to", e.target.value)}
        />
        <Checkbox
          label="Bekor qilinganlar bilan"
          checked={values.include_voided === "true"}
          onChange={(e) => set("include_voided", e.target.checked ? "true" : "")}
        />
      </FilterBar>
      <Card>
        <DataTable
          label="Xarajatlar"
          query={query}
          columns={columns}
          rowKey={(e) => e.id}
          empty="Xarajat yo‘q"
          onPage={setPage}
        />
      </Card>
      <Dialog open={creating} onOpenChange={setCreating} title="Xarajat kiritish">
        <ExpenseForm onDone={() => setCreating(false)} />
      </Dialog>
      <Dialog open={!!voiding} onOpenChange={(o) => !o && setVoiding(null)} title="Xarajatni bekor qilish">
        {voiding && <VoidForm expense={voiding} onDone={() => setVoiding(null)} />}
      </Dialog>
    </>
  );
}
