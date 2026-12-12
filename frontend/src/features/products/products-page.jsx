import { zodResolver } from "@hookform/resolvers/zod";
import { History, Pencil, Plus, Scale, Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { PageHeader } from "@/components/common/page";
import { EmptyState, ErrorState, Skeleton } from "@/components/common/states";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Confirm } from "@/components/ui/confirm";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input, Select, Textarea } from "@/components/ui/inputs";
import { useCan } from "@/features/auth/hooks";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { formatDateTime, formatMoney, formatQuantity } from "@/lib/format";
import { PRODUCT_CATEGORY, PRODUCT_MOVEMENT, UNIT, unitLabel } from "@/lib/labels";
import { trimZeros } from "@/lib/money";
import { useApi, useApiMutation } from "@/lib/query";
import { zMoney, zOptionalMoney, zQuantity, zText } from "@/lib/zod";

const productSchema = z.object({
  name: z.string().trim().min(2, "Kamida 2 belgi").max(100, "Ko‘pi bilan 100 belgi"),
  category: z.enum(Object.keys(PRODUCT_CATEGORY)),
  unit: z.enum(Object.keys(UNIT)),
  price: zMoney,
  wholesale_price: zOptionalMoney,
  min_stock: zQuantity,
  stock: zQuantity,
  description: zText(500),
  is_public: z.boolean(),
  is_active: z.boolean(),
});

function ProductForm({ product, onDone }) {
  const form = useForm({
    resolver: zodResolver(productSchema),
    defaultValues: {
      name: product?.name ?? "",
      category: product?.category ?? "HONEY",
      unit: product?.unit ?? "KG",
      price: product ? trimZeros(product.price) : "",
      wholesale_price: product?.wholesale_price ? trimZeros(product.wholesale_price) : "",
      min_stock: product ? formatQuantity(product.min_stock).replace(",", ".") : "0",
      stock: product ? formatQuantity(product.stock).replace(",", ".") : "0",
      description: product?.description ?? "",
      is_public: product?.is_public ?? true,
      is_active: product?.is_active ?? true,
    },
  });
  const { errors } = form.formState;
  const unit = useWatch({ control: form.control, name: "unit" });
  const save = useApiMutation({
    fn: (v) => {
      // On edit the stock is sent only when it was changed: it becomes an inventory correction.
      const unchanged = product && Number(v.stock) === Number(product.stock);
      const body = { ...v, wholesale_price: v.wholesale_price || null, stock: unchanged ? null : v.stock };
      return product ? api.put(`/products/${product.id}`, body) : api.post("/products", body);
    },
    success: "Mahsulot saqlandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(productSchema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      <Field label="Nomi" error={errors.name?.message} required className="sm:col-span-2">
        <Input data-autofocus placeholder="Tog‘ asali, Paxta asali..." {...form.register("name")} />
      </Field>
      <Field label="Turi" error={errors.category?.message}>
        <Select {...form.register("category")}>
          {Object.entries(PRODUCT_CATEGORY).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="O‘lchov birligi" error={errors.unit?.message}>
        <Select {...form.register("unit")}>
          {Object.entries(UNIT).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label={`Chakana narx, 1 ${unitLabel(unit)} (so‘m)`} error={errors.price?.message} required>
        <Input inputMode="decimal" {...form.register("price")} />
      </Field>
      <Field label="Ulgurji narx (so‘m)" error={errors.wholesale_price?.message} hint="Ulgurji, do‘kon mijozlari uchun">
        <Input inputMode="decimal" {...form.register("wholesale_price")} />
      </Field>
      <Field
        label={`Ombordagi qoldiq, ${unitLabel(unit)}`}
        error={errors.stock?.message}
        hint={product ? "O‘zgartirsangiz, ombor jurnaliga tuzatish bo‘lib yoziladi" : "Hozir omborda qancha bor"}
      >
        <Input inputMode="decimal" {...form.register("stock")} />
      </Field>
      <Field label="Minimal qoldiq" error={errors.min_stock?.message} hint="Shundan kamaysa ogohlantiriladi">
        <Input inputMode="decimal" {...form.register("min_stock")} />
      </Field>
      <Field label="Tavsif" error={errors.description?.message} className="sm:col-span-2">
        <Textarea rows={2} {...form.register("description")} />
      </Field>
      <div className="flex flex-wrap items-center justify-between gap-3 sm:col-span-2">
        <div className="flex gap-5">
          <Checkbox label="Saytda ko‘rsatish" {...form.register("is_public")} />
          <Checkbox label="Sotuvda" {...form.register("is_active")} />
        </div>
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}

const stockSchema = z.object({
  type: z.enum(["ADJUSTMENT", "WRITE_OFF"]),
  quantity: zQuantity,
  note: zText(500),
});

function StockForm({ product, onDone }) {
  const form = useForm({ resolver: zodResolver(stockSchema), defaultValues: { type: "ADJUSTMENT", quantity: "", note: "" } });
  const { errors } = form.formState;
  const type = useWatch({ control: form.control, name: "type" });
  const save = useApiMutation({
    fn: (v) => api.post(`/products/${product.id}/stock`, v),
    success: "Qoldiq yangilandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(stockSchema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <p className="text-muted">
        Hozirgi qoldiq: {formatQuantity(product.stock)} {unitLabel(product.unit)}
      </p>
      <Field label="Amal">
        <Select {...form.register("type")}>
          <option value="ADJUSTMENT">Inventarizatsiya (tortib ko‘rildi)</option>
          <option value="WRITE_OFF">Hisobdan chiqarish (buzildi, o‘z ehtiyoj)</option>
        </Select>
      </Field>
      <Field label={type === "ADJUSTMENT" ? "Haqiqiy qoldiq" : "Miqdor"} error={errors.quantity?.message} required>
        <Input data-autofocus inputMode="decimal" {...form.register("quantity")} />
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

function Movements({ product }) {
  const [page, setPage] = useState(1);
  const query = useApi(`/products/${product.id}/movements`, { page });
  return (
    <DataTable
      label="Ombor harakatlari"
      query={query}
      rowKey={(m) => m.id}
      empty="Harakat yo‘q"
      onPage={setPage}
      columns={[
        { header: "Vaqt", cell: (m) => <span className="whitespace-nowrap">{formatDateTime(m.created_at)}</span> },
        { header: "Turi", cell: (m) => PRODUCT_MOVEMENT[m.type] },
        { header: "O‘zgarish", numeric: true, cell: (m) => formatQuantity(m.delta) },
        { header: "Qoldiq", numeric: true, cell: (m) => formatQuantity(m.stock_after) },
        { header: "Izoh", secondary: true, cell: (m) => m.note || "—" },
        { header: "Xodim", secondary: true, cell: (m) => m.author_name ?? "—" },
      ]}
    />
  );
}

export function ProductsPage() {
  const can = useCan();
  const [dialog, setDialog] = useState(null);
  const [removing, setRemoving] = useState(null);
  const { data, error, refetch } = useApi("/products");
  const remove = useApiMutation({
    fn: (p) => api.delete(`/products/${p.id}`),
    success: (r) => (r.deleted ? "Mahsulot o‘chirildi" : "Tarixi bor: sotuvdan olindi (arxiv)"),
    onSuccess: () => setRemoving(null),
  });
  const close = () => setDialog(null);
  const titles = { new: "Yangi mahsulot", edit: "Mahsulot", stock: "Qoldiqni tuzatish", history: "Ombor harakatlari" };
  return (
    <>
      <PageHeader
        photo="products.jpg"
        position="center 55%"
        title="Mahsulot va narxlar"
        hint="Asal, mum, propolis, gulchang — narx va ombordagi qoldiq"
        actions={
          can("products.manage") && (
            <Button onClick={() => setDialog({ kind: "new" })}>
              <Plus aria-hidden /> Yangi mahsulot
            </Button>
          )
        }
      />
      {error && !data && <ErrorState message={error.message} onRetry={() => void refetch()} />}
      {!data && !error && <Skeleton className="h-48" />}
      {data?.length === 0 && (
        <Card>
          <EmptyState title="Mahsulot yo‘q" text="Avval sotiladigan asal turlarini qo‘shing." />
        </Card>
      )}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {data?.map((p) => (
          <Card key={p.id} className={p.is_active ? "p-5" : "p-5 opacity-60"}>
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-[13px] text-muted">{PRODUCT_CATEGORY[p.category]}</p>
                <h2 className="text-lg font-bold">{p.name}</h2>
              </div>
              <span className="flex flex-wrap justify-end gap-1">
                {!p.is_active && <Badge>Arxiv</Badge>}
                {p.is_low && <Badge tone="warning">Kam qoldi</Badge>}
                {!p.is_public && <Badge tone="info">Saytda yo‘q</Badge>}
              </span>
            </div>
            <p className="mt-3 text-2xl font-bold tabular-nums">
              {formatMoney(p.price)}
              <span className="text-sm font-normal text-muted"> / {unitLabel(p.unit)}</span>
            </p>
            {p.wholesale_price && <p className="text-[13px] text-muted">Ulgurji: {formatMoney(p.wholesale_price)}</p>}
            <p className="mt-2">
              Omborda:{" "}
              <span className="font-bold tabular-nums">
                {formatQuantity(p.stock)} {unitLabel(p.unit)}
              </span>
            </p>
            {p.description && <p className="mt-1 text-[13px] text-muted">{p.description}</p>}
            <div className="mt-3 flex flex-wrap gap-1 border-t border-border pt-3">
              <Button variant="ghost" size="sm" onClick={() => setDialog({ kind: "history", product: p })}>
                <History aria-hidden /> Tarix
              </Button>
              {can("harvests.manage") && (
                <Button variant="ghost" size="sm" onClick={() => setDialog({ kind: "stock", product: p })}>
                  <Scale aria-hidden /> Qoldiq
                </Button>
              )}
              {can("products.manage") && (
                <>
                  <Button variant="ghost" size="sm" onClick={() => setDialog({ kind: "edit", product: p })}>
                    <Pencil aria-hidden /> Tahrirlash
                  </Button>
                  {p.is_active && (
                    <Button variant="ghost" size="icon" aria-label={`${p.name}: o‘chirish`} onClick={() => setRemoving(p)}>
                      <Trash2 />
                    </Button>
                  )}
                </>
              )}
            </div>
          </Card>
        ))}
      </div>
      <Dialog
        open={dialog !== null}
        onOpenChange={(o) => !o && close()}
        title={dialog ? `${titles[dialog.kind]}${dialog.product && dialog.kind !== "edit" ? `: ${dialog.product.name}` : ""}` : ""}
        wide={dialog?.kind === "history"}
      >
        {dialog?.kind === "new" && <ProductForm onDone={close} />}
        {dialog?.kind === "edit" && <ProductForm product={dialog.product} onDone={close} />}
        {dialog?.kind === "stock" && <StockForm product={dialog.product} onDone={close} />}
        {dialog?.kind === "history" && <Movements product={dialog.product} />}
      </Dialog>
      <Confirm
        open={removing !== null}
        onOpenChange={(o) => !o && setRemoving(null)}
        title="Mahsulotni o‘chirish"
        text="Sotuv yoki hosil tarixi bo‘lsa, mahsulot o‘chirilmaydi, arxivga olinadi."
        confirmLabel="O‘chirish"
        loading={remove.isPending}
        onConfirm={() => remove.mutate(removing)}
      />
    </>
  );
}
