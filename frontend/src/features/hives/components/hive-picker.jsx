import { Select } from "@/components/ui/inputs";
import { useApi } from "@/lib/query";

/** Live hives of the chosen apiary; a short list, so a plain select is enough. */
export function HivePicker({ value, onChange, branchId, allowEmpty = "Uyani tanlang", ...props }) {
  const { data } = useApi("/hives/refs", { branch_id: branchId }, { staleTime: 60_000 });
  return (
    <Select value={value} onChange={(e) => onChange(e.target.value)} {...props}>
      <option value="">{allowEmpty}</option>
      {data?.map((h) => (
        <option key={h.id} value={h.id}>
          {h.code} · {h.branch_name}
        </option>
      ))}
    </Select>
  );
}
