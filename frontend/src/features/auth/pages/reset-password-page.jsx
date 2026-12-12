import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation } from "react-router";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/inputs";
import { AuthShell } from "@/features/auth/components/auth-shell";
import { confirmPasswordReset, toApiError } from "@/lib/api";
import { zPassword } from "@/lib/zod";

const schema = z
  .object({ password: zPassword, repeat: z.string() })
  .refine((v) => v.password === v.repeat, { path: ["repeat"], message: "Parollar mos emas" });

export function ResetPasswordPage() {
  // The token travels in the URL fragment, which browsers never send to servers or logs.
  const token = useLocation().hash.slice(1);
  const [done, setDone] = useState(false);
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { password: "", repeat: "" } });
  const { errors, isSubmitting } = form.formState;
  if (done) {
    return (
      <AuthShell title="Parol o‘rnatildi" text="Endi yangi parol bilan kirishingiz mumkin.">
        <Button asChild>
          <Link to="/login">Kirish sahifasi</Link>
        </Button>
      </AuthShell>
    );
  }
  const submit = form.handleSubmit(async ({ password }) => {
    try {
      await confirmPasswordReset(token, password);
      setDone(true);
    } catch (error) {
      form.setError("root", { message: toApiError(error).message });
    }
  });
  return (
    <AuthShell title="Yangi parol">
      <form onSubmit={submit} className="space-y-4" noValidate>
        <FormError message={token ? errors.root?.message : "Havola to‘liq emas"} />
        <Field label="Yangi parol" error={errors.password?.message} hint="Kamida 10 belgi">
          <Input type="password" autoComplete="new-password" {...form.register("password")} />
        </Field>
        <Field label="Parolni takrorlang" error={errors.repeat?.message}>
          <Input type="password" autoComplete="new-password" {...form.register("repeat")} />
        </Field>
        <Button type="submit" loading={isSubmitting} disabled={!token}>
          Saqlash
        </Button>
      </form>
    </AuthShell>
  );
}
