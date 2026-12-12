import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/inputs";
import { useBranchId } from "@/features/auth/hooks";
import { CustomerPicker } from "@/features/customers/components/customer-picker";
import { ReceiptDialog } from "@/features/payments/components/receipt-dialog";
import { usePaymentMethods } from "@/features/payments/hooks";
import { applyApiError } from "@/hooks/use-form-error";
import { useIdempotencyKey } from "@/hooks/use-idempotency-key";
import { api } from "@/lib/api";
import { formatDate, formatMoney } from "@/lib/format";
import { PURPOSE } from "@/lib/labels";
import { trimZeros } from "@/lib/money";
import { useApi, useApiMutation } from "@/lib/query";
import { zId, zPositiveMoney, zText } from "@/lib/zod";

const schema = z
  .object({
    purpose: z.enum(["SALE", "SERVICE", "OTHER"]),
    sale_id: z.string(),
    method_id: zId,
    amount: zPositiveMoney,
    note: zText(500),
  })
  .refine((v) => v.purpose !== "SALE" || v.sale_id, {
    path: ["sale_id"],
    message: "Sotuvni tanlang",
  });

export function PaymentDialog({ open, onOpenChange, customer, saleId }) {
  const [receipt, setReceipt] = useState(null);
  return (
    <>
      <Dialog open={open} onOpenChange={onOpenChange} title="To‘lov qabul qilish">
        {open && (
          <PaymentForm
            customer={customer}
            saleId={saleId}
            onDone={(p) => {
              onOpenChange(false);
              setReceipt(p.id);
            }}
          />
        )}
      </Dialog>
      <ReceiptDialog paymentId={receipt} onClose={() => setReceipt(null)} />
    </>
  );
}

function PaymentForm({ customer: fixed, saleId, onDone }) {
  const branchId = useBranchId();
  const [customer, setCustomer] = useState(fixed ?? null);
  const key = useIdempotencyKey();
  const { data: methods } = usePaymentMethods();
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      purpose: "SALE",
      sale_id: saleId ?? "",
      method_id: "",
      amount: "",
      note: "",
    },
  });
  const { errors } = form.formState;
  const purpose = useWatch({ control: form.control, name: "purpose" });
  const debts = useApi(
    "/sales",
    { customer_id: customer?.id, has_debt: true, page_size: 50 },
    { enabled: !!customer },
  );
  const unpaid = customer ? (debts.data?.items ?? []) : [];
  const save = useApiMutation({
    fn: (v) =>
      api.post(
        "/payments",
        {
          ...v,
          sale_id: v.purpose === "SALE" ? v.sale_id : null,
          customer_id: customer?.id ?? null,
          branch_id: branchId ?? null,
        },
        key.get(),
      ),
    success: "To‘lov qabul qilindi",
    silent: true,
    onSuccess: (p) => {
      key.renew();
      onDone(p);
    },
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  const pickSale = (id) => {
    form.setValue("sale_id", id, { shouldValidate: form.formState.isSubmitted });
    const sub = unpaid.find((s) => s.id === id);
    if (sub) form.setValue("amount", trimZeros(sub.balance));
  };
  return (
    <form
      noValidate
      className="space-y-4"
      onSubmit={form.handleSubmit((v) => {
        if (customer || v.purpose !== "SALE") save.mutate(v);
        else form.setError("root", { message: "Mijozni tanlang" });
      })}
    >
      <FormError message={errors.root?.message} />
      {!fixed && (
        <Field label="Mijoz" required={purpose === "SALE"}>
          <CustomerPicker
            value={customer}
            onChange={(c) => {
              setCustomer(c);
              form.setValue("sale_id", "");
            }}
          />
        </Field>
      )}
      <Field label="Maqsad" error={errors.purpose?.message}>
        <Select {...form.register("purpose")}>
          {Object.entries(PURPOSE).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </Select>
      </Field>
      {purpose === "SALE" && (
        <Field
          label="Nasiya sotuv"
          error={errors.sale_id?.message}
          hint={customer && debts.data && unpaid.length === 0 ? "Qarzdorlik yo‘q" : undefined}
          required
        >
          <Select {...form.register("sale_id")} onChange={(e) => pickSale(e.target.value)} disabled={!customer}>
            <option value="">Tanlang</option>
            {unpaid.map((s) => (
              <option key={s.id} value={s.id}>
                № {s.sale_no}, {formatDate(s.sold_on)}: qarz {formatMoney(s.balance)}
              </option>
            ))}
          </Select>
        </Field>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Summa (so‘m)" error={errors.amount?.message} required>
          <Input inputMode="decimal" autoComplete="off" {...form.register("amount")} />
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
      </div>
      <Field label="Izoh" error={errors.note?.message}>
        <Input {...form.register("note")} />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" loading={save.isPending}>
          Qabul qilish
        </Button>
      </div>
    </form>
  );
}
