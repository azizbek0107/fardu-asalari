import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/inputs";
import { WEEKDAYS } from "@/lib/labels";

export function WeeklyEditor({ label, value, onChange }) {
  const update = (index, patch) => onChange(value.map((r, i) => (i === index ? { ...r, ...patch } : r)));
  const last = value.at(-1);
  return (
    <fieldset>
      <legend className="mb-1.5 text-[13px] font-semibold">{label}</legend>
      <div className="space-y-2">
        {value.map((r, i) => (
          <div key={i} className="flex gap-2">
            <Select aria-label="Kun" value={r.weekday} onChange={(e) => update(i, { weekday: Number(e.target.value) })}>
              {WEEKDAYS.map((d, n) => (
                <option key={d} value={n + 1}>
                  {d}
                </option>
              ))}
            </Select>
            <Input
              type="time"
              aria-label="Boshlanish"
              value={r.start_time}
              onChange={(e) => update(i, { start_time: e.target.value })}
            />
            <Input
              type="time"
              aria-label="Tugash"
              value={r.end_time}
              onChange={(e) => update(i, { end_time: e.target.value })}
            />
            <Button
              variant="ghost"
              size="icon"
              className="size-10 shrink-0"
              aria-label="O‘chirish"
              onClick={() => onChange(value.filter((_, n) => n !== i))}
            >
              <Trash2 />
            </Button>
          </div>
        ))}
        <Button
          variant="outline"
          size="sm"
          onClick={() =>
            onChange([
              ...value,
              {
                weekday: last ? (last.weekday % 7) + 1 : 1,
                start_time: last?.start_time ?? "09:00",
                end_time: last?.end_time ?? "18:00",
              },
            ])
          }
        >
          <Plus aria-hidden /> Kun qo‘shish
        </Button>
      </div>
    </fieldset>
  );
}

export const fromApiRanges = (ranges) =>
  ranges.map((r) => ({ ...r, start_time: r.start_time.slice(0, 5), end_time: r.end_time.slice(0, 5) }));
