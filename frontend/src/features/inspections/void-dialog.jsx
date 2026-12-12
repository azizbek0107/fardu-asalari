import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { useApiMutation } from "@/lib/query";
import { zReason } from "@/lib/zod";

const schema = z.object({ reason: zReason });

/** Records are never deleted: a mistaken one is voided with a reason. */
export function VoidDialog({ open, onOpenChange, title, text, path }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={title} description={text}>
      {open && path && <VoidForm path={path} onDone={() => onOpenChange(false)} />}
    </Dialog>
  );
}

function VoidForm({ path, onDone }) {
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { reason: "" } });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: (v) => api.post(path, v),
    success: "Bekor qilindi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, ["reason"]),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <Field label="Sabab" error={errors.reason?.message} required>
        <Input data-autofocus {...form.register("reason")} />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" variant="danger" loading={save.isPending}>
          Bekor qilish
        </Button>
      </div>
    </form>
  );
}
