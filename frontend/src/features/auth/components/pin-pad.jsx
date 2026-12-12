import { Delete } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { cn } from "@/lib/utils";

const KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9"];

/**
 * Four dots and a round keypad. Digits can also be typed on the keyboard; Backspace deletes.
 * `onComplete(pin)` is called with all four digits and may return a promise: while it runs the pad
 * is busy; if it rejects the dots shake and clear.
 */
export function PinPad({ onComplete, error, busy, footer }) {
  const [digits, setDigits] = useState("");
  const [shake, setShake] = useState(0);

  const submit = useCallback(
    async (pin) => {
      try {
        await onComplete(pin);
      } catch {
        setShake((n) => n + 1);
      } finally {
        setDigits("");
      }
    },
    [onComplete],
  );

  const press = useCallback(
    (key) => {
      if (busy) return;
      setDigits((current) => {
        if (key === "back") return current.slice(0, -1);
        if (current.length >= 4) return current;
        const next = current + key;
        if (next.length === 4) setTimeout(() => void submit(next), 120);
        return next;
      });
    },
    [busy, submit],
  );

  useEffect(() => {
    const onKey = (event) => {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) return;
      if (/^\d$/.test(event.key)) press(event.key);
      else if (event.key === "Backspace") press("back");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [press]);

  return (
    <div className="flex flex-col items-center">
      <div
        key={shake}
        className={cn("pin-dots flex gap-4", shake > 0 && "pin-shake")}
        role="img"
        aria-label={`${digits.length} ta raqam kiritildi, 4 tadan`}
      >
        {[0, 1, 2, 3].map((i) => (
          <span key={i} className={cn("pin-dot", i < digits.length && "pin-dot-on")} />
        ))}
      </div>
      <p className="mt-4 min-h-6 text-center text-[14px] font-semibold text-danger" role="alert" aria-live="assertive">
        {error}
      </p>
      <div className="mt-3 grid grid-cols-3 gap-3" aria-busy={busy || undefined}>
        {KEYS.map((k) => (
          <button key={k} type="button" className="pin-key" onClick={() => press(k)} disabled={busy}>
            {k}
          </button>
        ))}
        <span />
        <button type="button" className="pin-key" onClick={() => press("0")} disabled={busy}>
          0
        </button>
        <button
          type="button"
          className="pin-key pin-key-ghost"
          onClick={() => press("back")}
          disabled={busy || digits.length === 0}
          aria-label="Oxirgi raqamni o‘chirish"
        >
          <Delete className="size-6" aria-hidden />
        </button>
      </div>
      {footer && <div className="mt-6 text-center text-[14px]">{footer}</div>}
    </div>
  );
}
