import { AuthShell } from "@/features/auth/components/auth-shell";
import { PasswordForm } from "@/features/auth/components/password-form";

export const ForcePasswordChange = () => (
  <AuthShell
    title="Parolni yangilang"
    text="Vaqtinchalik parol bilan kirdingiz. Davom etish uchun o‘z parolingizni o‘rnating."
  >
    <PasswordForm />
  </AuthShell>
);
