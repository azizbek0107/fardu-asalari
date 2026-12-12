import { ClipboardCheck, Plus, Syringe } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { FilterBar, PageHeader, Stat } from "@/components/common/page";
import { Skeleton } from "@/components/common/states";
import { SearchInput } from "@/components/common/search-input";
import { DataTable } from "@/components/tables/data-table";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { HiveFormDialog } from "@/features/hives/components/hive-form-dialog";
import { HiveStatus, Strength } from "@/features/hives/components/hive-status";
import { InspectionDialog } from "@/features/hives/components/inspection-dialog";
import { TreatmentDialog } from "@/features/hives/components/treatment-dialog";
import { useFilters } from "@/hooks/use-filters";
import { formatDate } from "@/lib/format";
import { HIVE_ATTENTION, HIVE_STATUS, HIVE_TYPE } from "@/lib/labels";
import { useApi } from "@/lib/query";

const columns = [
  {
    header: "Uya",
    cell: (h) => (
      <div>
        <Link to={`/hives/${h.id}`} className="font-bold hover:underline">
          {h.code}
        </Link>
        <p className="text-[13px] text-muted">{h.branch_name}</p>
      </div>
    ),
  },
  { header: "Holat", cell: (h) => <HiveStatus hive={h} /> },
  { header: "Kuchi", cell: (h) => <Strength value={h.strength} /> },
  {
    header: "Ona ari",
    secondary: true,
    cell: (h) => (h.queen_year ? `${h.queen_year}${h.queen_marked ? " · belgili" : ""}` : "—"),
  },
  {
    header: "Uya / zot",
    secondary: true,
    cell: (h) => (
      <div>
        {HIVE_TYPE[h.hive_type]}, {h.frames} ramka
        {h.breed && <p className="text-[13px] text-muted">{h.breed}</p>}
      </div>
    ),
  },
  {
    header: "Oxirgi ko‘rik",
    numeric: true,
    cell: (h) =>
      h.last_inspected_on ? (
        <div>
          {formatDate(h.last_inspected_on)}
          <p className="text-[13px] text-muted">{h.days_since_inspection} kun oldin</p>
        </div>
      ) : (
        <span className="text-muted">Hali yo‘q</span>
      ),
  },
];

export function HivesPage() {
  const can = useCan();
  const navigate = useNavigate();
  const branchId = useBranchId();
  const [dialog, setDialog] = useState(null);
  const { values, page, set, setPage } = useFilters(["search", "status", "attention"]);
  const query = useApi("/hives", {
    ...values,
    live_only: values.status ? false : true,
    branch_id: branchId,
    page,
    page_size: 50,
  });
  const { data: summary } = useApi("/hives/summary", { branch_id: branchId });
  const close = () => setDialog(null);
  const attention = (key) => set("attention", values.attention === key ? "" : key);
  return (
    <>
      <PageHeader
        photo="hives.jpg"
        position="center 40%"
        title="Ari oilalari"
        hint={summary && `${summary.total_live} ta tirik oila`}
        actions={
          <>
            {can("inspections.create") && (
              <Button variant="outline" onClick={() => setDialog("inspect")}>
                <ClipboardCheck aria-hidden /> Ko‘rik
              </Button>
            )}
            {can("treatments.manage") && (
              <Button variant="outline" onClick={() => setDialog("treat")}>
                <Syringe aria-hidden /> Davolash
              </Button>
            )}
            {can("hives.manage") && (
              <Button onClick={() => setDialog("new")}>
                <Plus aria-hidden /> Yangi oila
              </Button>
            )}
          </>
        }
      />
      {!summary && (
        // Same size as the cards below, so nothing jumps when the numbers arrive.
        <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4" aria-hidden>
          {Array.from({ length: 4 }, (_, i) => (
            <Skeleton key={i} className="h-[106px] sm:h-[112px]" />
          ))}
        </div>
      )}
      {summary && (
        <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
          {[
            ["OVERDUE", summary.overdue],
            ["WEAK", summary.weak],
            ["UNDER_TREATMENT", summary.under_treatment],
            ["QUEENLESS", summary.by_status.find((s) => s.status === "QUEENLESS")?.count ?? 0],
          ].map(([key, count]) => (
            <button
              key={key}
              type="button"
              className="text-left"
              aria-pressed={key === "QUEENLESS" ? values.status === key : values.attention === key}
              onClick={() => (key === "QUEENLESS" ? set("status", values.status === key ? "" : key) : attention(key))}
            >
              <Stat label={HIVE_ATTENTION[key] ?? "Onasiz oilalar"} value={count} hint="Bosib filtrlash" />
            </button>
          ))}
        </div>
      )}
      <FilterBar>
        <SearchInput value={values.search} onChange={(v) => set("search", v)} placeholder="Uya raqami, zot, izoh" />
        <Select aria-label="Holat" value={values.status} onChange={(e) => set("status", e.target.value)}>
          <option value="">Tirik oilalar</option>
          {Object.entries(HIVE_STATUS).map(([v, { label }]) => (
            <option key={v} value={v}>
              {label}
            </option>
          ))}
        </Select>
        <Select aria-label="E’tibor talab" value={values.attention} onChange={(e) => set("attention", e.target.value)}>
          <option value="">Barchasi</option>
          {Object.entries(HIVE_ATTENTION).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </FilterBar>
      <Card>
        <DataTable
          label="Ari oilalari"
          query={query}
          columns={columns}
          rowKey={(h) => h.id}
          empty="Ari oilasi topilmadi"
          emptyText="Yangi oila qo‘shing yoki filtrni o‘zgartiring."
          onPage={setPage}
        />
      </Card>
      <HiveFormDialog
        open={dialog === "new"}
        onOpenChange={(o) => !o && close()}
        onSaved={(h) => void navigate(`/hives/${h.id}`)}
      />
      <InspectionDialog open={dialog === "inspect"} onOpenChange={(o) => !o && close()} />
      <TreatmentDialog open={dialog === "treat"} onOpenChange={(o) => !o && close()} />
    </>
  );
}
