import { useState } from "react";
import { Combobox } from "@/components/common/combobox";
import { formatPhone } from "@/lib/format";
import { useApi } from "@/lib/query";

export function CustomerPicker({ value, onChange, ...aria }) {
  const [term, setTerm] = useState("");
  const query = useApi("/customers/lookup", { q: term }, { enabled: term.length >= 2 });
  return (
    <Combobox
      {...aria}
      placeholder="Ism, telefon yoki kod"
      term={term}
      onTerm={setTerm}
      options={term.length >= 2 ? (query.data ?? []) : []}
      loading={query.isFetching}
      optionKey={(c) => c.id}
      optionLabel={(c) => `${c.full_name} · ${formatPhone(c.phone)} · ${c.code}`}
      selectedLabel={value ? `${value.full_name} (${value.code})` : null}
      onSelect={onChange}
      onClear={() => onChange(null)}
    />
  );
}
