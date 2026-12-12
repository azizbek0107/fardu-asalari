import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";
import { useAuthStore } from "@/app/store/auth";
import { AuthShell } from "@/features/auth/components/auth-shell";
import { PinPad } from "@/features/auth/components/pin-pad";
import { api, logout, toApiError } from "@/lib/api";

// Same list as the backend (WEAK_PINS in app/modules/auth/service.py); the server stays authoritative.
const WEAK_PINS = new Set(["1234", "4321", "0123", "3210", "1111", "0000", "2580", "1212", "6969", "1122"]);
const isWeak = (pin) => WEAK_PINS.has(pin) || new Set(pin).size === 1;

const ForgotLink = ({ children = "PIN kodni unutdim — login va parol bilan kirish" }) => (
  <button
    type="button"
    onClick={() => void logout().catch(() => undefined)}
    className="font-semibold text-info underline-offset-4 hover:underline"
  >
    {children}
  </button>
);

/** Shown every time the app is opened while a session exists. */
export function PinLock({ fullName }) {
  const setPinOk = useAuthStore((s) => s.setPinOk);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const check = async (pin) => {
    setBusy(true);
    setError("");
    try {
      await api.post("/auth/pin/verify", { pin });
      setPinOk(true);
    } catch (e) {
      const failure = toApiError(e);
      if (failure.code === "pin_locked" || failure.status === 401) {
        // The session is already gone on the server; the login page shows next.
        toast.error(failure.message, { duration: 8000 });
        if (failure.code !== "pin_locked") await logout().catch(() => undefined);
      } else {
        setError(failure.message);
      }
      throw failure;
    } finally {
      setBusy(false);
    }
  };
  return (
    <AuthShell title="PIN kodni kiriting" text={fullName ? `${fullName}, ilovani ochish uchun 4 xonali PIN kod.` : undefined}>
      <PinPad onComplete={check} error={error} busy={busy} footer={<ForgotLink />} />
    </AuthShell>
  );
}

/** After the first password login: choose a PIN, then confirm it. */
export function PinSetup() {
  const client = useQueryClient();
  const setPinOk = useAuthStore((s) => s.setPinOk);
  const [first, setFirst] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const step = async (pin) => {
    setError("");
    if (first === null) {
      if (isWeak(pin)) {
        setError("Bu PIN juda oson. Boshqa 4 ta raqam tanlang");
        throw new Error("weak");
      }
      setFirst(pin);
      return;
    }
    if (pin !== first) {
      setFirst(null);
      setError("PIN kodlar mos kelmadi. Qaytadan kiriting");
      throw new Error("mismatch");
    }
    setBusy(true);
    try {
      await api.put("/auth/pin", { pin });
      setPinOk(true);
      toast.success("PIN kod o‘rnatildi");
      await client.invalidateQueries({ queryKey: ["/auth/me"] });
    } catch (e) {
      setFirst(null);
      setError(toApiError(e).message);
      throw e;
    } finally {
      setBusy(false);
    }
  };
  return (
    <AuthShell
      title={first === null ? "PIN kod o‘rnating" : "PIN kodni takrorlang"}
      text={
        first === null
          ? "Endi ilovani har ochganingizda parol o‘rniga shu 4 xonali kod so‘raladi."
          : "Tasdiqlash uchun o‘sha 4 ta raqamni yana bir bor kiriting."
      }
    >
      <PinPad onComplete={step} error={error} busy={busy} footer={first !== null && <button type="button" className="font-semibold text-info hover:underline" onClick={() => setFirst(null)}>← Boshqa PIN tanlash</button>} />
    </AuthShell>
  );
}
