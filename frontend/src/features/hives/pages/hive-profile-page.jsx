import { ArrowLeft, ClipboardCheck, Droplet, Pencil, Printer, Repeat, Syringe } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { PageHeader } from "@/components/common/page";
import { ErrorState, Skeleton } from "@/components/common/states";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { useCan } from "@/features/auth/hooks";
import { HarvestDialog } from "@/features/harvests/harvest-dialog";
import { HiveFormDialog } from "@/features/hives/components/hive-form-dialog";
import { HiveStatus, Strength } from "@/features/hives/components/hive-status";
import { InspectionDialog } from "@/features/hives/components/inspection-dialog";
import { StatusDialog } from "@/features/hives/components/status-dialog";
import { TreatmentDialog } from "@/features/hives/components/treatment-dialog";
import { api } from "@/lib/api";
import { formatDate, formatQuantity } from "@/lib/format";
import { DISEASE, HIVE_TYPE, TEMPER, unitLabel } from "@/lib/labels";
import { useApi } from "@/lib/query";

function Fact({ label, children }) {
  return (
    <div className="flex justify-between gap-3 border-b border-border py-2 last:border-0">
      <dt className="text-muted">{label}</dt>
      <dd className="text-right font-semibold">{children}</dd>
    </div>
  );
}

/** The QR label is protected by the API token, so it is fetched and shown as a blob. */
function QrLabel({ hive }) {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    let current = null;
    let alive = true;
    api
      .blob(`/hives/${hive.id}/qr.svg`)
      .then((blob) => {
        if (alive) setUrl((current = URL.createObjectURL(blob)));
      })
      .catch(() => undefined);
    return () => {
      alive = false;
      if (current) URL.revokeObjectURL(current);
    };
  }, [hive.id]);
  return (
    <div className="print-area flex flex-col items-center gap-2 p-4 text-center">
      {url ? (
        <img src={url} alt={`Uya ${hive.code} QR kodi`} className="size-40 bg-white p-2" />
      ) : (
        <Skeleton className="size-40" />
      )}
      <p className="font-display text-3xl font-bold">{hive.code}</p>
      <p className="text-[13px] text-muted">{hive.branch_name}</p>
    </div>
  );
}

const inspectionColumns = [
  { header: "Sana", cell: (i) => <span className="whitespace-nowrap">{formatDate(i.inspected_on)}</span> },
  { header: "Kuchi", cell: (i) => <Strength value={i.strength} /> },
  {
    header: "Ona ari",
    cell: (i) =>
      i.queen_seen || i.eggs_seen ? (
        <Badge tone="success">{i.queen_seen ? "Ko‘rindi" : "Tuxum bor"}</Badge>
      ) : (
        <Badge tone="warning">Ko‘rinmadi</Badge>
      ),
  },
  { header: "Ramkalar", secondary: true, cell: (i) => `qurt ${i.brood_frames} · asal ${i.honey_frames}` },
  {
    header: "Kasallik",
    secondary: true,
    cell: (i) => (i.disease === "NONE" ? "—" : <Badge tone="danger">{DISEASE[i.disease]}</Badge>),
  },
  {
    header: "Izoh",
    secondary: true,
    cell: (i) => (
      <div className="max-w-xs">
        {i.notes || "—"}
        {i.next_action && <p className="text-[13px] text-muted">Keyin: {i.next_action}</p>}
      </div>
    ),
  },
  { header: "Asalarichi", secondary: true, cell: (i) => i.inspector_name ?? "—" },
];

const treatmentColumns = [
  { header: "Sana", cell: (t) => formatDate(t.treated_on) },
  { header: "Kasallik", cell: (t) => DISEASE[t.disease] },
  { header: "Dori", cell: (t) => `${t.medicine}${t.dose ? `, ${t.dose}` : ""}` },
  {
    header: "Asal olinmaydi",
    cell: (t) => (t.is_active ? <Badge tone="danger">{formatDate(t.withdrawal_until)} gacha</Badge> : "Tugagan"),
  },
];

const harvestColumns = [
  { header: "Sana", cell: (h) => formatDate(h.harvested_on) },
  { header: "Mahsulot", cell: (h) => h.product_name },
  { header: "Miqdor", numeric: true, cell: (h) => `${formatQuantity(h.quantity)} ${unitLabel(h.unit)}` },
  { header: "Namlik", numeric: true, secondary: true, cell: (h) => (h.moisture ? `${formatQuantity(h.moisture)}%` : "—") },
];

function History({ path, hiveId, columns, empty }) {
  const [page, setPage] = useState(1);
  const query = useApi(path, { hive_id: hiveId, page });
  return <DataTable label={empty} query={query} columns={columns} rowKey={(r) => r.id} empty={empty} onPage={setPage} />;
}

export function HiveProfilePage() {
  const { hiveId } = useParams();
  const can = useCan();
  const [dialog, setDialog] = useState(null);
  const { data: hive, error, refetch } = useApi(`/hives/${hiveId}`);
  if (error && !hive) return <ErrorState message={error.message} onRetry={() => void refetch()} />;
  if (!hive) return <Skeleton className="h-64" />;
  const live = hive.status === "ACTIVE" || hive.status === "QUEENLESS";
  const close = () => setDialog(null);
  return (
    <>
      <Button asChild variant="ghost" size="sm" className="mb-2">
        <Link to="/hives">
          <ArrowLeft aria-hidden /> Ari oilalari
        </Link>
      </Button>
      <PageHeader
        photo="inspections.jpg"
        position="center 40%"
        title={`Uya ${hive.code}`}
        hint={`${hive.branch_name} · ${HIVE_TYPE[hive.hive_type]}`}
        actions={
          live && (
            <>
              {can("inspections.create") && (
                <Button onClick={() => setDialog("inspect")}>
                  <ClipboardCheck aria-hidden /> Ko‘rik
                </Button>
              )}
              {can("treatments.manage") && (
                <Button variant="outline" onClick={() => setDialog("treat")}>
                  <Syringe aria-hidden /> Davolash
                </Button>
              )}
              {can("harvests.manage") && (
                <Button variant="outline" onClick={() => setDialog("harvest")} disabled={!!hive.withdrawal_until}>
                  <Droplet aria-hidden /> Hosil
                </Button>
              )}
            </>
          )
        }
      />
      <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
        <Card>
          <CardHeader
            title="Oila haqida"
            actions={
              can("hives.manage") && (
                <div className="flex gap-1">
                  <Button variant="ghost" size="sm" onClick={() => setDialog("status")}>
                    <Repeat aria-hidden /> Holat
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setDialog("edit")}>
                    <Pencil aria-hidden /> Tahrirlash
                  </Button>
                </div>
              )
            }
          />
          <CardBody>
            <div className="mb-3">
              <HiveStatus hive={hive} />
            </div>
            <dl className="grid gap-x-8 sm:grid-cols-2">
              <Fact label="Kuchi">
                <Strength value={hive.strength} />
              </Fact>
              <Fact label="Fe’li">{TEMPER[hive.temper]}</Fact>
              <Fact label="Ona ari">
                {hive.queen_year ?? "—"}
                {hive.queen_marked && " · belgili"}
              </Fact>
              <Fact label="Zot">{hive.breed || "—"}</Fact>
              <Fact label="Ramka / magazin">
                {hive.frames} / {hive.supers}
              </Fact>
              <Fact label="Kelib chiqishi">{hive.origin || "—"}</Fact>
              <Fact label="O‘rnatilgan">{formatDate(hive.installed_on)}</Fact>
              <Fact label="Oxirgi ko‘rik">
                {hive.last_inspected_on ? `${formatDate(hive.last_inspected_on)} (${hive.days_since_inspection} kun)` : "—"}
              </Fact>
              {hive.closed_on && <Fact label="Yopilgan">{formatDate(hive.closed_on)}</Fact>}
            </dl>
            {hive.notes && <p className="mt-3 whitespace-pre-line text-muted">{hive.notes}</p>}
          </CardBody>
        </Card>
        <Card>
          <CardHeader
            title="QR yorliq"
            actions={
              <Button variant="ghost" size="sm" onClick={() => window.print()}>
                <Printer aria-hidden /> Chop etish
              </Button>
            }
          />
          <QrLabel hive={hive} />
        </Card>
      </div>
      <Card className="mt-4">
        <CardBody>
          <Tabs
            label="Tarix"
            items={[
              {
                value: "inspections",
                label: "Ko‘riklar",
                content: <History path="/inspections" hiveId={hive.id} columns={inspectionColumns} empty="Ko‘rik yo‘q" />,
              },
              {
                value: "treatments",
                label: "Davolash",
                content: <History path="/treatments" hiveId={hive.id} columns={treatmentColumns} empty="Davolash yo‘q" />,
              },
              {
                value: "harvests",
                label: "Hosil",
                content: <History path="/harvests" hiveId={hive.id} columns={harvestColumns} empty="Hosil yo‘q" />,
              },
            ]}
          />
        </CardBody>
      </Card>
      <HiveFormDialog open={dialog === "edit"} onOpenChange={(o) => !o && close()} hive={hive} />
      <StatusDialog open={dialog === "status"} onOpenChange={(o) => !o && close()} hive={hive} />
      <InspectionDialog open={dialog === "inspect"} onOpenChange={(o) => !o && close()} hive={hive} />
      <TreatmentDialog open={dialog === "treat"} onOpenChange={(o) => !o && close()} hive={hive} />
      <HarvestDialog open={dialog === "harvest"} onOpenChange={(o) => !o && close()} hive={hive} />
    </>
  );
}
