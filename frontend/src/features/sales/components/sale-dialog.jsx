import { Minus, Plus, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { CustomerPicker } from "@/features/customers/components/customer-picker";
import { ReceiptDialog } from "@/features/payments/components/receipt-dialog";
import { usePaymentMethods } from "@/features/payments/hooks";
import { useIdempotencyKey } from "@/hooks/use-idempotency-key";
import { api } from "@/lib/api";
import { formatMoney, formatQuantity } from "@/lib/format";
import { unitLabel } from "@/lib/labels";
import { fromMinor, toMinor, trimZeros } from "@/lib/money";
import { useApi, useApiMutation } from "@/lib/query";

const QTY = /^\d{1,9}([.,]\d{1,3})?$/;
const MONEY = /^\d{1,12}([.,]\d{1,2})?$/;
const dot = (v) => v.replace(/\s/g, "").replace(",", ".");

/** Price of `quantity` units in tiyin, computed in BigInt to avoid floats. */
function lineMinor(price, quantity) {
  if (!QTY.test(quantity)) return 0n;
  const [whole, frac = ""] = dot(quantity).split(".");
  const milli = BigInt(whole) * 1000n + BigInt(frac.padEnd(3, "0"));
  return (toMinor(dot(price)) * milli + 500n) / 1000n;
}

export function SaleDialog({ open, onOpenChange, customer }) {
  const [receipt, setReceipt] = useState(null);
  return (
    <>
      <Dialog open={open} onOpenChange={onOpenChange} title="Yangi sotuv" wide>
        {open && (
          <SaleForm
            fixedCustomer={customer}
            onDone={(paymentId) => {
              onOpenChange(false);
              if (paymentId) setReceipt(paymentId);
            }}
          />
        )}
      </Dialog>
      <ReceiptDialog paymentId={receipt} onClose={() => setReceipt(null)} />
    </>
  );
}

function SaleForm({ fixedCustomer, onDone }) {
  const can = useCan();
  const branchId = useBranchId();
  const key = useIdempotencyKey();
  const { data: products } = useApi("/products", { active_only: true });
  const { data: methods } = usePaymentMethods();
  const [customer, setCustomer] = useState(fixedCustomer ?? null);
  const [lines, setLines] = useState([]);
  const [discount, setDiscount] = useState("");
  const [paid, setPaid] = useState(null); // null: follows the total
  const [methodId, setMethodId] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const wholesale = customer && customer.kind !== "RETAIL";
  const byId = useMemo(() => new Map((products ?? []).map((p) => [p.id, p])), [products]);
  const priceOf = (p) => (wholesale && p.wholesale_price ? p.wholesale_price : p.price);
  const priced = lines.map((l) => {
    const p = byId.get(l.product_id);
    const price = l.price ?? (p ? priceOf(p) : "0");
    return { ...l, product: p, unit_price: price, total: p ? lineMinor(price, l.quantity) : 0n };
  });
  const subtotal = priced.reduce((sum, l) => sum + l.total, 0n);
  const discountMinor = MONEY.test(discount) ? toMinor(dot(discount)) : 0n;
  const total = subtotal > discountMinor ? subtotal - discountMinor : 0n;
  const paying = paid === null ? total : MONEY.test(paid) ? toMinor(dot(paid)) : 0n;
  const debt = total > paying ? total - paying : 0n;

  const add = (productId) => {
    if (!productId) return;
    setLines((ls) => (ls.some((l) => l.product_id === productId) ? ls : [...ls, { product_id: productId, quantity: "1", price: null }]));
  };
  const update = (id, change) => setLines((ls) => ls.map((l) => (l.product_id === id ? { ...l, ...change } : l)));
  const step = (id, delta) =>
    setLines((ls) =>
      ls.map((l) => {
        if (l.product_id !== id || !QTY.test(l.quantity)) return l;
        const next = Math.max(0.5, Number(dot(l.quantity)) + delta);
        return { ...l, quantity: String(Math.round(next * 1000) / 1000) };
      }),
    );

  const save = useApiMutation({
    fn: (body) => api.post("/sales", body, key.get()),
    success: (s) => `Sotuv №${s.sale_no} rasmiylashtirildi`,
    silent: true,
    onSuccess: async (sale) => {
      key.renew();
      const payments = sale.paid_amount !== "0.00" ? await api.get("/payments", { sale_id: sale.id }) : null;
      onDone(payments?.items[0]?.id);
    },
    onError: (e) => setError(e.message),
  });

  const submit = (e) => {
    e.preventDefault();
    setError("");
    if (priced.length === 0) return setError("Kamida bitta mahsulot qo‘shing");
    if (priced.some((l) => !QTY.test(l.quantity) || toMinor(dot(l.quantity)) === 0n)) return setError("Miqdorni tekshiring");
    if (priced.some((l) => !MONEY.test(dot(l.unit_price)))) return setError("Narxni tekshiring");
    if (discount && !MONEY.test(discount)) return setError("Chegirma noto‘g‘ri");
    if (paying > 0n && !methodId) return setError("To‘lov usulini tanlang");
    if (debt > 0n && !customer) return setError("Nasiyaga sotish uchun mijozni tanlang");
    save.mutate({
      customer_id: customer?.id ?? null,
      branch_id: branchId ?? null,
      items: priced.map((l) => ({
        product_id: l.product_id,
        quantity: dot(l.quantity),
        unit_price: l.price === null ? null : dot(l.price),
      })),
      discount: discount ? dot(discount) : "0",
      payment: paying > 0n ? { method_id: methodId, amount: fromMinor(paying) } : null,
      note,
    });
  };

  return (
    <form noValidate onSubmit={submit} className="space-y-4">
      <FormError message={error} />
      {!fixedCustomer && (
        <Field label="Mijoz" hint="Chakana savdoda bo‘sh qoldirish mumkin">
          <CustomerPicker value={customer} onChange={setCustomer} />
        </Field>
      )}
      <Field label="Mahsulot qo‘shish">
        <Select data-autofocus value="" onChange={(e) => add(e.target.value)}>
          <option value="">Tanlang…</option>
          {products?.map((p) => (
            <option key={p.id} value={p.id} disabled={p.stock === "0.000"}>
              {p.name} — {formatMoney(priceOf(p))} / {unitLabel(p.unit)} (omborda {formatQuantity(p.stock)})
            </option>
          ))}
        </Select>
      </Field>
      {priced.length > 0 && (
        <ul className="divide-y divide-border rounded-md border border-border">
          {priced.map((l) => (
            <li key={l.product_id} className="grid items-center gap-2 p-3 sm:grid-cols-[1fr_150px_130px_120px_auto]">
              <div>
                <p className="font-semibold">{l.product?.name}</p>
                <p className="text-[13px] text-muted">
                  Omborda {l.product ? formatQuantity(l.product.stock) : "—"} {l.product && unitLabel(l.product.unit)}
                </p>
              </div>
              <div className="flex items-center gap-1">
                <Button variant="ghost" size="icon" aria-label="Kamaytirish" onClick={() => step(l.product_id, -0.5)}>
                  <Minus />
                </Button>
                <Input
                  aria-label={`${l.product?.name}: miqdor`}
                  inputMode="decimal"
                  className="text-center"
                  value={l.quantity}
                  onChange={(e) => update(l.product_id, { quantity: e.target.value })}
                />
                <Button variant="ghost" size="icon" aria-label="Ko‘paytirish" onClick={() => step(l.product_id, 0.5)}>
                  <Plus />
                </Button>
              </div>
              <Input
                aria-label={`${l.product?.name}: narx`}
                inputMode="decimal"
                disabled={!can("sales.discount")}
                value={l.price ?? trimZeros(l.unit_price)}
                onChange={(e) => update(l.product_id, { price: e.target.value })}
              />
              <span className="text-right font-bold tabular-nums">{formatMoney(fromMinor(l.total))}</span>
              <Button
                variant="ghost"
                size="icon"
                aria-label={`${l.product?.name}: olib tashlash`}
                onClick={() => setLines((ls) => ls.filter((x) => x.product_id !== l.product_id))}
              >
                <Trash2 />
              </Button>
            </li>
          ))}
        </ul>
      )}
      <div className="grid gap-4 sm:grid-cols-3">
        {can("sales.discount") && (
          <Field label="Chegirma (so‘m)">
            <Input inputMode="decimal" value={discount} onChange={(e) => setDiscount(e.target.value)} />
          </Field>
        )}
        <Field label="To‘lanadi (so‘m)" hint={debt > 0n ? `Nasiya: ${formatMoney(fromMinor(debt))}` : undefined}>
          <Input
            inputMode="decimal"
            value={paid ?? trimZeros(fromMinor(total))}
            onChange={(e) => setPaid(e.target.value)}
          />
        </Field>
        <Field label="To‘lov usuli">
          <Select value={methodId} onChange={(e) => setMethodId(e.target.value)}>
            <option value="">Tanlang</option>
            {methods?.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </Select>
        </Field>
      </div>
      <Field label="Izoh">
        <Input value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} />
      </Field>
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
        <p className="text-lg">
          Jami: <span className="font-bold tabular-nums">{formatMoney(fromMinor(total))}</span>
          {wholesale && <span className="ml-2 text-[13px] text-muted">ulgurji narx</span>}
        </p>
        <Button type="submit" loading={save.isPending}>
          Sotish
        </Button>
      </div>
    </form>
  );
}
