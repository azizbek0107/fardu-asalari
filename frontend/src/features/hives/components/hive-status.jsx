import { Badge } from "@/components/ui/badge";
import { formatDate } from "@/lib/format";
import { HIVE_STATUS } from "@/lib/labels";

export function HiveStatus({ hive }) {
  const status = HIVE_STATUS[hive.status] ?? { label: hive.status, tone: "neutral" };
  return (
    <span className="flex flex-wrap gap-1">
      <Badge tone={status.tone}>{status.label}</Badge>
      {hive.is_overdue && <Badge tone="warning">Ko‘rik kechikdi</Badge>}
      {hive.is_weak && <Badge tone="warning">Kuchsiz</Badge>}
      {hive.withdrawal_until && <Badge tone="danger">Asal olinmaydi: {formatDate(hive.withdrawal_until)} gacha</Badge>}
    </span>
  );
}

/** 1..10 shown as ten small cells, like frames in a box. */
export function Strength({ value }) {
  return (
    <span className="inline-flex items-center gap-2" role="img" aria-label={`Kuchi ${value} / 10`}>
      <span className="flex gap-0.5" aria-hidden>
        {Array.from({ length: 10 }, (_, i) => (
          <span key={i} className={i < value ? "h-3 w-1.5 rounded-sm bg-accent" : "h-3 w-1.5 rounded-sm bg-surface-2"} />
        ))}
      </span>
      <span className="tabular-nums">{value}</span>
    </span>
  );
}
