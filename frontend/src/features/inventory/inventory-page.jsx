import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeftRight, History, Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { FilterBar, PageHeader } from "@/components/common/page";
import { SearchInput } from "@/components/common/search-input";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input, Select } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { useFilters } from "@/hooks/use-filters";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { formatDateTime, formatMoney, formatQuantity } from "@/lib/format";
import { MOVEMENT_TYPE } from "@/lib/labels";
import { trimZeros } from "@/lib/money";
import { useApi, useApiMutation } from "@/lib/query";
import { zMoney, zName, zOptionalMoney, zQuantity, zText } from "@/lib/zod";

const itemSchema = z.object({
  name: zName,
  sku: z.string().trim().max(40, "Ko‘pi bilan 40 belgi"),
  unit: z.string().trim().min(1, "Birlikni kiriting").max(20, "Ko‘pi bilan 20 belgi"),
  min_quantity: zQuantity,
  sale_price: zMoney,
  is_active: z.boolean(),
});

function ItemForm({ item, onDone }) {
  const branchId = useBranchId();
  const form = useForm({
    resolver: zodResolver(itemSchema),
    defaultValues: {
      name: item?.name ?? "",
      sku: item?.sku ?? "",
      unit: item?.unit ?? "dona",
      min_quantity: item ? formatQuantity(item.min_quantity) : "0",
      sale_price: item ? trimZeros(item.sale_price) : "0",
      is_active: item?.is_active ?? true,
    },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ is_active, ...v }) =>
      item
        ? api.patch(`/inventory/${item.id}`, { ...v, is_active })
        : api.post("/inventory", { ...v, branch_id: branchId ?? null }),
    success: "Mahsulot saqlandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(itemSchema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      <Field label="Nomi" error={errors.name?.message} required className="sm:col-span-2">
        <Input {...form.register("name")} />
      </Field>
      <Field label="SKU" error={errors.sku?.message}>
        <Input {...form.register("sku")} />
      </Field>
      <Field label="O‘lchov birligi" error={errors.unit?.message} required>
        <Input {...form.register("unit")} />
      </Field>
      <Field label="Minimal qoldiq" error={errors.min_quantity?.message} hint="Shundan kamaysa ogohlantiriladi">
        <Input inputMode="decimal" {...form.register("min_quantity")} />
      </Field>
      <Field label="Sotuv narxi (so‘m)" error={errors.sale_price?.message}>
        <Input inputMode="decimal" {...form.register("sale_price")} />
      </Field>
      <div className="flex items-center justify-between sm:col-span-2">
        {item ? <Checkbox label="Faol" {...form.register("is_active")} /> : <span />}
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}

const moveSchema = z.object({
  type: z.enum(Object.keys(MOVEMENT_TYPE)),
  quantity: zQuantity,
  unit_price: zOptionalMoney,
  note: zText(500),
});

function MoveForm({ item, onDone }) {
  const form = useForm({
    resolver: zodResolver(moveSchema),
    defaultValues: { type: "PURCHASE", quantity: "", unit_price: "", note: "" },
  });
  const { errors } = form.formState;
  const type = useWatch({ control: form.control, name: "type" });
  const save = useApiMutation({
    fn: (v) => api.post(`/inventory/${item.id}/movements`, { ...v, unit_price: v.unit_price || null }),
    success: "Harakat qayd etildi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(moveSchema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <p className="text-muted">
        Hozirgi qoldiq: {formatQuantity(item.quantity)} {item.unit}
      </p>
      <Field label="Harakat turi">
        <Select {...form.register("type")}>
          {Object.entries(MOVEMENT_TYPE).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field
        label={type === "ADJUSTMENT" ? "Sanalgan haqiqiy qoldiq" : "Miqdor"}
        error={errors.quantity?.message}
        required
      >
        <Input inputMode="decimal" {...form.register("quantity")} />
      </Field>
      <Field label="Birlik narxi (so‘m)" error={errors.unit_price?.message}>
        <Input inputMode="decimal" {...form.register("unit_price")} />
      </Field>
      <Field label="Izoh" error={errors.note?.message}>
        <Input {...form.register("note")} />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}

function MovementHistory({ item }) {
  const [page, setPage] = useState(1);
  const query = useApi(`/inventory/${item.id}/movements`, { page });
  return (
    <DataTable
      label="Harakatlar"
      query={query}
      rowKey={(m) => m.id}
      empty="Harakat yo‘q"
      onPage={setPage}
      columns={[
        { header: "Vaqt", cell: (m) => <span className="whitespace-nowrap">{formatDateTime(m.created_at)}</span> },
        { header: "Turi", cell: (m) => MOVEMENT_TYPE[m.type] },
        { header: "O‘zgarish", numeric: true, cell: (m) => formatQuantity(m.delta) },
        { header: "Qoldiq", numeric: true, cell: (m) => formatQuantity(m.quantity_after) },
        { header: "Xodim", secondary: true, cell: (m) => m.author_name ?? "—" },
      ]}
    />
  );
}

export function InventoryPage() {
  const manage = useCan()("inventory.manage");
  const branchId = useBranchId();
  const [dialog, setDialog] = useState(null);
  const { values, page, set, setPage } = useFilters(["search", "low_only"]);
  const query = useApi("/inventory", { ...values, page, branch_id: branchId });
  const close = () => setDialog(null);
  const columns = [
    {
      header: "Mahsulot",
      cell: (i) => (
        <div>
          <span className="font-bold">{i.name}</span>
          {i.sku && <p className="text-[13px] text-muted">{i.sku}</p>}
        </div>
      ),
    },
    {
      header: "Qoldiq",
      numeric: true,
      cell: (i) => (
        <span className="whitespace-nowrap">
          {formatQuantity(i.quantity)} {i.unit} {i.is_low && <Badge tone="warning">Kam</Badge>}
        </span>
      ),
    },
    { header: "Minimal", numeric: true, secondary: true, cell: (i) => formatQuantity(i.min_quantity) },
    { header: "Sotuv narxi", numeric: true, secondary: true, cell: (i) => formatMoney(i.sale_price) },
    {
      header: "Amallar",
      className: "w-32",
      cell: (i) => (
        <div className="flex">
          <Button
            variant="ghost"
            size="icon"
            aria-label={`${i.name}: tarix`}
            onClick={() => setDialog({ kind: "history", item: i })}
          >
            <History />
          </Button>
          {manage && (
            <>
              <Button
                variant="ghost"
                size="icon"
                aria-label={`${i.name}: harakat`}
                onClick={() => setDialog({ kind: "move", item: i })}
              >
                <ArrowLeftRight />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                aria-label={`${i.name}: tahrirlash`}
                onClick={() => setDialog({ kind: "edit", item: i })}
              >
                <Pencil />
              </Button>
            </>
          )}
        </div>
      ),
    },
  ];
  const title =
    dialog === null || dialog.kind === "new"
      ? "Yangi mahsulot"
      : dialog.kind === "edit"
        ? "Mahsulot"
        : dialog.item.name;
  return (
    <>
      <PageHeader photo="harvests.jpg" position="center 60%"
        title="Ombor"
        hint="Uya, ramka, mum asos, oziqa, dori va idishlar"
        actions={
          manage && (
            <Button onClick={() => setDialog({ kind: "new" })}>
              <Plus aria-hidden /> Yangi mahsulot
            </Button>
          )
        }
      />
      <FilterBar>
        <SearchInput value={values.search} onChange={(v) => set("search", v)} placeholder="Nomi yoki SKU" />
        <Checkbox
          label="Faqat kam qolganlar"
          checked={values.low_only === "true"}
          onChange={(e) => set("low_only", e.target.checked ? "true" : "")}
        />
      </FilterBar>
      <Card>
        <DataTable
          label="Mahsulotlar"
          query={query}
          columns={columns}
          rowKey={(i) => i.id}
          empty="Mahsulot yo‘q"
          onPage={setPage}
        />
      </Card>
      <Dialog
        open={dialog !== null}
        onOpenChange={(o) => !o && close()}
        title={title}
        wide={dialog?.kind === "history"}
      >
        {dialog?.kind === "new" && <ItemForm onDone={close} />}
        {dialog?.kind === "edit" && <ItemForm item={dialog.item} onDone={close} />}
        {dialog?.kind === "move" && <MoveForm item={dialog.item} onDone={close} />}
        {dialog?.kind === "history" && <MovementHistory item={dialog.item} />}
      </Dialog>
    </>
  );
}
