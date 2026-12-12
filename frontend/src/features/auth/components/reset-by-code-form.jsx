import { zodResolver } from "@hookform/resolvers/zod";
import { MailCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/inputs";
import { applyApiError } from "@/hooks/use-form-error";
import { confirmResetCode, requestResetCode, toApiError } from "@/lib/api";
import { PHONE_HINT, zPassword, zPhone } from "@/lib/zod";

const RESEND_SECONDS = 60;

const requestSchema = z.object({
  email: z.string().trim().pipe(z.email("Email noto‘g‘ri")),
  phone: zPhone,
});

const confirmSchema = z
  .object({
    code: z
      .string()
      .trim()
      .regex(/^\d{6}$/, "Kod 6 ta raqamdan iborat"),
    new_password: zPassword,
    repeat: z.string(),
  })
  .refine((v) => v.new_password === v.repeat, { path: ["repeat"], message: "Parollar mos emas" });

function RequestStep({ onSent }) {
  const form = useForm({ resolver: zodResolver(requestSchema), defaultValues: { email: "", phone: "" } });
  const { errors, isSubmitting } = form.formState;
  const submit = form.handleSubmit(async (values) => {
    try {
      const result = await requestResetCode(values);
      onSent(values, result);
    } catch (error) {
      applyApiError(toApiError(error), form.setError, ["email", "phone"]);
    }
  });
  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <FormError message={errors.root?.message} />
      <Field label="Email" error={errors.email?.message}>
        <Input type="email" autoComplete="email" inputMode="email" data-autofocus {...form.register("email")} />
      </Field>
      <Field label="Telefon raqam" error={errors.phone?.message} hint={PHONE_HINT}>
        <Input type="tel" autoComplete="tel" inputMode="tel" {...form.register("phone")} />
      </Field>
      <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>
        Kod yuborish
      </Button>
    </form>
  );
}

function ConfirmStep({ contact, sentMessage, onDone }) {
  const [seconds, setSeconds] = useState(RESEND_SECONDS);
  const [notice, setNotice] = useState(sentMessage);
  const form = useForm({
    resolver: zodResolver(confirmSchema),
    defaultValues: { code: "", new_password: "", repeat: "" },
  });
  const { errors, isSubmitting } = form.formState;

  useEffect(() => {
    if (seconds <= 0) return;
    const timer = setTimeout(() => setSeconds((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [seconds]);

  const resend = async () => {
    try {
      const result = await requestResetCode(contact);
      setNotice(result.message);
      setSeconds(RESEND_SECONDS);
      form.clearErrors("root");
    } catch (error) {
      form.setError("root", { message: toApiError(error).message });
    }
  };

  const submit = form.handleSubmit(async ({ code, new_password }) => {
    try {
      await confirmResetCode({ ...contact, code, new_password });
      onDone();
    } catch (error) {
      const failure = toApiError(error);
      if (failure.code === "weak_password") form.setError("new_password", { message: failure.message });
      else form.setError("code", { message: failure.message });
    }
  });

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <p className="flex gap-2 rounded-md bg-success-soft px-3 py-2 text-[14px] text-success" role="status">
        <MailCheck className="mt-0.5 size-4 shrink-0" aria-hidden />
        <span>
          {notice}: <b>{contact.email}</b>
        </span>
      </p>
      <FormError message={errors.root?.message} />
      <Field label="Emailga kelgan kod" error={errors.code?.message}>
        <Input
          data-autofocus
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
          className="text-center font-display text-2xl tracking-[0.5em]"
          {...form.register("code")}
        />
      </Field>
      <Field label="Yangi parol" error={errors.new_password?.message} hint="Kamida 10 belgi">
        <Input type="password" autoComplete="new-password" {...form.register("new_password")} />
      </Field>
      <Field label="Yangi parolni takrorlang" error={errors.repeat?.message}>
        <Input type="password" autoComplete="new-password" {...form.register("repeat")} />
      </Field>
      <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>
        Parolni tiklash
      </Button>
      <div className="text-center text-[14px]">
        {seconds > 0 ? (
          <span className="text-muted">Kodni qayta yuborish: {seconds} soniya</span>
        ) : (
          <button type="button" onClick={() => void resend()} className="font-semibold text-info hover:underline">
            Kodni qayta yuborish
          </button>
        )}
      </div>
    </form>
  );
}

/** Two steps on the back of the login card: contact details, then the emailed code. */
export function ResetByCodeForm({ onBack, onDone, onAdminLink }) {
  const [sent, setSent] = useState(null);
  return (
    <div className="space-y-4">
      {sent ? (
        <ConfirmStep contact={sent.contact} sentMessage={sent.message} onDone={onDone} />
      ) : (
        <RequestStep onSent={(contact, result) => setSent({ contact, message: result.message })} />
      )}
      <div className="flex flex-wrap justify-between gap-2 text-[14px]">
        <button type="button" onClick={onBack} className="font-semibold text-info hover:underline">
          ← Kirishga qaytish
        </button>
        <button type="button" onClick={onAdminLink} className="text-muted hover:underline">
          Administrator havola berganmi?
        </button>
      </div>
    </div>
  );
}
