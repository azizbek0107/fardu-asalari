import { zodResolver } from "@hookform/resolvers/zod";
import { prefersReducedMotion } from "@/lib/utils";
import { useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { Navigate, useLocation } from "react-router";
import { z } from "zod";
import { useAuthStore } from "@/app/store/auth";
import { Field, FormError } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/inputs";
import { AuthShell } from "@/features/auth/components/auth-shell";
import { ForgotPasswordDialog } from "@/features/auth/components/forgot-password-dialog";
import { ResetByCodeForm } from "@/features/auth/components/reset-by-code-form";
import { login, toApiError } from "@/lib/api";

const schema = z.object({
  username: z.string().trim().min(1, "Loginni kiriting"),
  password: z.string().min(1, "Parolni kiriting"),
});

const SPIN_MS = 1800;

const TITLES = {
  login: { title: "Tizimga kirish" },
  reset: {
    title: "Parolni tiklash",
    text: "Hisobingizdagi email va telefon raqamni kiriting. Emailga 6 xonali kod yuboriladi.",
  },
};

/** Honey covers the card and the new form is swapped in while it is hidden (see .auth-card-pour). */
function useSpin() {
  const [spinning, setSpinning] = useState(false);
  const timers = useRef([]);
  const spin = (swap) => {
    if (prefersReducedMotion()) {
      swap();
      return;
    }
    timers.current.forEach(clearTimeout);
    setSpinning(true);
    timers.current = [setTimeout(swap, SPIN_MS / 2), setTimeout(() => setSpinning(false), SPIN_MS)];
  };
  return { spinning, spin };
}

function LoginForm({ notice, onForgot }) {
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { username: "", password: "" } });
  const { errors, isSubmitting } = form.formState;
  const submit = form.handleSubmit(async ({ username, password }) => {
    try {
      await login(username, password);
    } catch (error) {
      form.setError("root", { message: toApiError(error).message });
      form.resetField("password");
    }
  });
  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      {notice && (
        <p role="status" className="rounded-md bg-success-soft px-3 py-2 text-success">
          {notice}
        </p>
      )}
      <FormError message={errors.root?.message} />
      <Field label="Login" error={errors.username?.message}>
        <Input autoComplete="username" autoCapitalize="none" autoFocus {...form.register("username")} />
      </Field>
      <Field label="Parol" error={errors.password?.message}>
        <Input type="password" autoComplete="current-password" {...form.register("password")} />
      </Field>
      <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>
        Kirish
      </Button>
      <div className="text-center">
        <button
          type="button"
          onClick={onForgot}
          className="rounded-sm text-[14px] font-semibold text-info underline-offset-4 hover:underline"
        >
          Parolni unutdingizmi?
        </button>
      </div>
    </form>
  );
}

export function LoginPage() {
  const status = useAuthStore((s) => s.status);
  const location = useLocation();
  const [mode, setMode] = useState("login");
  const [notice, setNotice] = useState(null);
  const [adminLink, setAdminLink] = useState(false);
  const { spinning, spin } = useSpin();

  if (status === "authenticated") {
    const from = location.state?.from;
    return <Navigate to={from?.startsWith("/") ? from : "/"} replace />;
  }
  const goTo = (next, message = null) =>
    spin(() => {
      setMode(next);
      setNotice(message);
    });

  return (
    <AuthShell {...TITLES[mode]} spinning={spinning}>
      {mode === "login" ? (
        <LoginForm notice={notice} onForgot={() => goTo("reset")} />
      ) : (
        <ResetByCodeForm
          onBack={() => goTo("login")}
          onDone={() => goTo("login", "Parol yangilandi. Yangi parol bilan kiring.")}
          onAdminLink={() => setAdminLink(true)}
        />
      )}
      <ForgotPasswordDialog open={adminLink} onOpenChange={setAdminLink} />
    </AuthShell>
  );
}
