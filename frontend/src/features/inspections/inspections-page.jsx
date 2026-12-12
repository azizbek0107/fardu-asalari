import { Ban, ClipboardCheck, Syringe } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { FilterBar, PageHeader } from "@/components/common/page";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Checkbox, Input, Select } from "@/components/ui/inputs";
import { Tabs } from "@/components/ui/tabs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { Strength } from "@/features/hives/components/hive-status";
import { InspectionDialog } from "@/features/hives/components/inspection-dialog";
import { TreatmentDialog } from "@/features/hives/components/treatment-dialog";
import { VoidDialog } from "@/features/inspections/void-dialog";
import { useFilters } from "@/hooks/use-filters";
import { formatDate, formatQuantity } from "@/lib/format";
import { DISEASE } from "@/lib/labels";
import { useApi } from "@/lib/query";

const hiveLink = (row) => (
  <Link to={`/hives/${row.hive_id}`} className="font-bold hover:underline">
    {row.hive_code}
  </Link>
);

function Inspections({ onVoid }) {
  const can = useCan();
  const branchId = useBranchId();
  const { values, page, set, setPage } = useFilters(["disease", "date_from", "date_to"]);
  const query = useApi("/inspections", { ...values, branch_id: branchId, page });
  const columns = [
    { header: "Sana", cell: (i) => <span className="whitespace-nowrap">{formatDate(i.inspected_on)}</span> },
    { header: "Uya", cell: hiveLink },
    { header: "Kuchi", cell: (i) => <Strength value={i.strength} /> },
    {
      header: "Ona ari",
      cell: (i) =>
        i.queen_seen || i.eggs_seen ? <Badge tone="success">Bor</Badge> : <Badge tone="warning">Ko‘rinmadi</Badge>,
    },
    {
      header: "Ramkalar",
      secondary: true,
      cell: (i) => `qurt ${i.brood_frames} · asal ${i.honey_frames}${i.queen_cells ? ` · ona katak ${i.queen_cells}` : ""}`,
    },
    {
      header: "Kasallik / oziqa",
      secondary: true,
      cell: (i) => (
        <span className="flex flex-wrap gap-1">
          {i.disease !== "NONE" && <Badge tone="danger">{DISEASE[i.disease]}</Badge>}
          {i.feed_kg && <Badge tone="info">{formatQuantity(i.feed_kg)} kg oziqa</Badge>}
          {i.disease === "NONE" && !i.feed_kg && "—"}
        </span>
      ),
    },
    { header: "Keyingi ish", secondary: true, cell: (i) => i.next_action || "—" },
    { header: "Asalarichi", secondary: true, cell: (i) => i.inspector_name ?? "—" },
    {
      header: "Amal",
      className: "w-16",
      cell: (i) =>
        can("hives.manage") && (
          <Button variant="ghost" size="icon" aria-label="Bekor qilish" onClick={() => onVoid(`/inspections/${i.id}/void`)}>
            <Ban />
          </Button>
        ),
    },
  ];
  return (
    <>
      <FilterBar>
        <Select aria-label="Kasallik" value={values.disease} onChange={(e) => set("disease", e.target.value)}>
          <option value="">Barcha ko‘riklar</option>
          {Object.entries(DISEASE)
            .filter(([v]) => v !== "NONE")
            .map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
        </Select>
        <Input type="date" aria-label="Boshlanish" value={values.date_from} onChange={(e) => set("date_from", e.target.value)} />
        <Input type="date" aria-label="Tugash" value={values.date_to} onChange={(e) => set("date_to", e.target.value)} />
      </FilterBar>
      <DataTable label="Ko‘riklar" query={query} columns={columns} rowKey={(i) => i.id} empty="Ko‘rik yo‘q" onPage={setPage} />
    </>
  );
}

function Treatments({ onVoid }) {
  const can = useCan();
  const branchId = useBranchId();
  const [activeOnly, setActiveOnly] = useState(true);
  const [page, setPage] = useState(1);
  const query = useApi("/treatments", { active_only: activeOnly, branch_id: branchId, page });
  const columns = [
    { header: "Sana", cell: (t) => formatDate(t.treated_on) },
    { header: "Uya", cell: hiveLink },
    { header: "Kasallik", cell: (t) => DISEASE[t.disease] },
    { header: "Dori", cell: (t) => `${t.medicine}${t.dose ? `, ${t.dose}` : ""}` },
    {
      header: "Asal olinmaydi",
      cell: (t) => (t.is_active ? <Badge tone="danger">{formatDate(t.withdrawal_until)} gacha</Badge> : "Tugagan"),
    },
    { header: "Xodim", secondary: true, cell: (t) => t.author_name ?? "—" },
    {
      header: "Amal",
      className: "w-16",
      cell: (t) =>
        can("treatments.manage") && (
          <Button variant="ghost" size="icon" aria-label="Bekor qilish" onClick={() => onVoid(`/treatments/${t.id}/void`)}>
            <Ban />
          </Button>
        ),
    },
  ];
  return (
    <>
      <FilterBar>
        <Checkbox label="Faqat amaldagi (asal olinmaydigan)" checked={activeOnly} onChange={(e) => setActiveOnly(e.target.checked)} />
      </FilterBar>
      <DataTable label="Davolash" query={query} columns={columns} rowKey={(t) => t.id} empty="Davolash yozuvi yo‘q" onPage={setPage} />
    </>
  );
}

export function InspectionsPage() {
  const can = useCan();
  const [dialog, setDialog] = useState(null);
  const close = () => setDialog(null);
  return (
    <>
      <PageHeader
        photo="treatments.jpg"
        position="center 35%"
        title="Ko‘rik va davolash"
        hint="Uyalar holati jurnali"
        actions={
          <>
            {can("inspections.create") && (
              <Button onClick={() => setDialog({ kind: "inspect" })}>
                <ClipboardCheck aria-hidden /> Ko‘rik yozish
              </Button>
            )}
            {can("treatments.manage") && (
              <Button variant="outline" onClick={() => setDialog({ kind: "treat" })}>
                <Syringe aria-hidden /> Davolash
              </Button>
            )}
          </>
        }
      />
      <Card>
        <CardBody>
          <Tabs
            label="Jurnal"
            items={[
              { value: "inspections", label: "Ko‘riklar", content: <Inspections onVoid={(path) => setDialog({ kind: "void", path })} /> },
              { value: "treatments", label: "Davolash", content: <Treatments onVoid={(path) => setDialog({ kind: "void", path })} /> },
            ]}
          />
        </CardBody>
      </Card>
      <InspectionDialog open={dialog?.kind === "inspect"} onOpenChange={(o) => !o && close()} />
      <TreatmentDialog open={dialog?.kind === "treat"} onOpenChange={(o) => !o && close()} />
      <VoidDialog
        open={dialog?.kind === "void"}
        onOpenChange={(o) => !o && close()}
        title="Yozuvni bekor qilish"
        text="Yozuv o‘chirilmaydi, bekor qilingan deb belgilanadi."
        path={dialog?.path}
      />
    </>
  );
}
