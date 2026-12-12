import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { useApiMutation } from "@/lib/query";
import { zPassword } from "@/lib/zod";

const schema = z
  .object({
    current_password: z.string().min(1, "Joriy parolni kiriting"),
    new_password: zPassword,
    repeat: z.string(),
  })
  .refine((v) => v.new_password === v.repeat, { path: ["repeat"], message: "Parollar mos emas" });

export function PasswordForm({ onDone }) {
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: { current_password: "", new_password: "", repeat: "" },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ current_password, new_password }) => api.post("/auth/change-password", { current_password, new_password }),
    success: "Parol o‘zgartirildi",
    silent: true,
    onSuccess: () => {
      form.reset();
      onDone?.();
    },
    onError: (e) => applyApiError(e, form.setError, ["current_password", "new_password"]),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <Field label="Joriy parol" error={errors.current_password?.message} required>
        <Input type="password" autoComplete="current-password" {...form.register("current_password")} />
      </Field>
      <Field label="Yangi parol" error={errors.new_password?.message} hint="Kamida 10 belgi" required>
        <Input type="password" autoComplete="new-password" {...form.register("new_password")} />
      </Field>
      <Field label="Yangi parolni takrorlang" error={errors.repeat?.message} required>
        <Input type="password" autoComplete="new-password" {...form.register("repeat")} />
      </Field>
      <Button type="submit" loading={save.isPending}>
        Parolni saqlash
      </Button>
    </form>
  );
}
