import { useState } from "react";
import { DataTable } from "@/components/tables/data-table";
import { formatDateTime } from "@/lib/format";
import { useApi } from "@/lib/query";

function describe(changes) {
  if (!changes) return "";
  return Object.entries(changes)
    .map(([key, value]) => {
      const text = (v) => (v === null ? "—" : Array.isArray(v) ? v.join(", ") : String(v));
      return Array.isArray(value) && value.length === 2
        ? `${key}: ${text(value[0])} → ${text(value[1])}`
        : `${key}: ${text(value)}`;
    })
    .join("; ");
}

const columns = [
  {
    header: "Vaqt",
    cell: (a) => <span className="whitespace-nowrap tabular-nums">{formatDateTime(a.created_at)}</span>,
  },
  { header: "Kim", cell: (a) => a.actor_name ?? "Tizim" },
  { header: "Amal", cell: (a) => <code className="text-[13px]">{a.action}</code> },
  {
    header: "Tafsilot",
    secondary: true,
    cell: (a) => <p className="max-w-xl text-[13px] break-words text-muted">{describe(a.changes)}</p>,
  },
  { header: "IP", secondary: true, cell: (a) => a.ip ?? "—" },
];

export function AuditTable({ params = {} }) {
  const [page, setPage] = useState(1);
  const query = useApi("/audit-logs", { ...params, page });
  return (
    <DataTable
      label="Audit jurnali"
      query={query}
      columns={columns}
      rowKey={(a) => a.id}
      empty="Yozuv yo‘q"
      onPage={setPage}
    />
  );
}
