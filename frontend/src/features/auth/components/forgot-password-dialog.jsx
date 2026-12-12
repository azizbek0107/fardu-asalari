import { KeyRound } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { Field } from "@/components/common/field";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/inputs";

/** Accepts the whole link an administrator copied, or just the code after "#". */
export function extractResetToken(value) {
  const text = value.trim();
  const token = text.includes("#") ? text.slice(text.lastIndexOf("#") + 1) : text;
  return /^[A-Za-z0-9_-]{20,200}$/.test(token) ? token : null;
}

export function ForgotPasswordDialog({ open, onOpenChange }) {
  const navigate = useNavigate();
  const [link, setLink] = useState("");
  const [error, setError] = useState(null);
  const submit = (event) => {
    event.preventDefault();
    const token = extractResetToken(link);
    if (!token) {
      setError("Havola to‘liq emas. Administrator bergan havolani butunligicha qo‘ying.");
      return;
    }
    onOpenChange(false);
    navigate(`/reset-password#${token}`);
  };
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title="Parolni unutdingizmi?">
      <div className="space-y-5">
        <ol className="list-decimal space-y-2 pl-5 text-[14px]">
          <li>Ferma administratoriga murojaat qiling.</li>
          <li>
            Administrator <b>Sozlamalar → Foydalanuvchilar</b> bo‘limida ismingiz yonidagi kalit tugmasini bosib, siz uchun
            tiklash havolasini yaratadi.
          </li>
          <li>Havola bir marta ishlaydi va 1 soat amal qiladi. Uni oching yoki pastga qo‘ying.</li>
        </ol>
        <form onSubmit={submit} className="space-y-3" noValidate>
          <Field label="Tiklash havolasi" error={error ?? undefined}>
            <Input
              data-autofocus
              value={link}
              onChange={(e) => {
                setLink(e.target.value);
                setError(null);
              }}
              placeholder="http://…/reset-password#…"
              autoComplete="off"
            />
          </Field>
          <Button type="submit" className="w-full">
            <KeyRound aria-hidden /> Yangi parol o‘rnatish
          </Button>
        </form>
        <p className="text-[13px] text-muted">
          Bosh administrator parolini unutgan bo‘lsa, serverda <code>python -m app.cli create-admin</code> buyrug‘i bilan
          yangi bosh administrator yaratiladi.
        </p>
      </div>
    </Dialog>
  );
}
