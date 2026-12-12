import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, Textarea } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { useIdempotencyKey } from "@/hooks/use-idempotency-key";
import { api } from "@/lib/api";
import { formatMoney } from "@/lib/format";
import { exceeds, subtract, trimZeros } from "@/lib/money";
import { useApiMutation } from "@/lib/query";
import { zPositiveMoney, zReason } from "@/lib/zod";

export function RefundDialog({ payment, onClose }) {
  return (
    <Dialog
      open={!!payment}
      onOpenChange={(o) => !o && onClose()}
      title="To‘lovni qaytarish"
      description="Asl to‘lov o‘zgarmaydi, alohida qaytarish yozuvi yaratiladi."
    >
      {payment && <RefundForm payment={payment} onClose={onClose} />}
    </Dialog>
  );
}

function RefundForm({ payment, onClose }) {
  const left = subtract(payment.amount, payment.refunded_amount);
  const key = useIdempotencyKey();
  const schema = z.object({
    amount: zPositiveMoney.refine((v) => !exceeds(v, left), `Ko‘pi bilan ${formatMoney(left)}`),
    reason: zReason,
  });
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { amount: trimZeros(left), reason: "" } });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: (v) => api.post(`/payments/${payment.id}/refund`, v, key.get()),
    success: "To‘lov qaytarildi",
    silent: true,
    onSuccess: onClose,
    onError: (e) => applyApiError(e, form.setError, ["amount", "reason"]),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <Field label="Summa (so‘m)" error={errors.amount?.message} required>
        <Input inputMode="decimal" {...form.register("amount")} />
      </Field>
      <Field label="Sabab" error={errors.reason?.message} required>
        <Textarea {...form.register("reason")} />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" variant="danger" loading={save.isPending}>
          Qaytarish
        </Button>
      </div>
    </form>
  );
}
