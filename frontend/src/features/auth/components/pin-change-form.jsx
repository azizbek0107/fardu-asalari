import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { useApiMutation } from "@/lib/query";

const pin = z.string().regex(/^\d{4}$/, "4 ta raqam kiriting");
const schema = z
  .object({ pin, confirm: z.string(), password: z.string().min(1, "Joriy parolni kiriting") })
  .refine((v) => v.pin === v.confirm, { path: ["confirm"], message: "PIN kodlar mos kelmadi" });

export function PinChangeForm() {
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { pin: "", confirm: "", password: "" } });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ pin: value, password }) => api.put("/auth/pin", { pin: value, password }),
    success: "PIN kod o‘zgartirildi",
    silent: true,
    onSuccess: () => form.reset(),
    onError: (e) => {
      if (e.code === "invalid_password") form.setError("password", { message: e.message });
      else if (e.code === "weak_pin") form.setError("pin", { message: e.message });
      else applyApiError(e, form.setError, ["pin", "password"]);
    },
  });
  const digits = { inputMode: "numeric", maxLength: 4, autoComplete: "off", type: "password" };
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      <Field label="Yangi PIN" error={errors.pin?.message} required>
        <Input {...digits} {...form.register("pin")} />
      </Field>
      <Field label="PIN'ni takrorlang" error={errors.confirm?.message} required>
        <Input {...digits} {...form.register("confirm")} />
      </Field>
      <Field label="Joriy parol" error={errors.password?.message} required className="sm:col-span-2">
        <Input type="password" autoComplete="current-password" {...form.register("password")} />
      </Field>
      <div className="flex justify-end sm:col-span-2">
        <Button type="submit" loading={save.isPending}>
          PIN'ni saqlash
        </Button>
      </div>
    </form>
  );
}
