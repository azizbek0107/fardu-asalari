import { Search } from "lucide-react";
import { useEffect, useState } from "react";
import { Input } from "@/components/ui/inputs";

/** Debounced, so typing does not send a request per key. */
export function SearchInput({ value, onChange, placeholder }) {
  const [text, setText] = useState(value);
  useEffect(() => {
    if (text === value) return;
    const timer = setTimeout(() => onChange(text.trim()), 300);
    return () => clearTimeout(timer);
  }, [text, value, onChange]);
  return (
    <div className="relative sm:min-w-72">
      <Search className="pointer-events-none absolute top-3 left-3 size-4 text-muted" aria-hidden />
      <Input
        type="search"
        className="pl-9"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={placeholder}
        aria-label={placeholder}
        maxLength={100}
      />
    </div>
  );
}
