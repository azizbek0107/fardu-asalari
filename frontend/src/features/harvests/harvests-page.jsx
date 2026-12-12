import { Ban, Plus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { FilterBar, PageHeader, Stat } from "@/components/common/page";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { HarvestDialog } from "@/features/harvests/harvest-dialog";
import { VoidDialog } from "@/features/inspections/void-dialog";
import { useFilters } from "@/hooks/use-filters";
import { formatDate, formatQuantity, todayIso } from "@/lib/format";
import { unitLabel } from "@/lib/labels";
import { useApi } from "@/lib/query";

const seasonStart = () => `${new Date().getFullYear()}-01-01`;

export function HarvestsPage() {
  const can = useCan();
  const branchId = useBranchId();
  const [dialog, setDialog] = useState(null);
  const { values, page, set, setPage } = useFilters(["product_id", "date_from", "date_to"]);
  const query = useApi("/harvests", { ...values, branch_id: branchId, page });
  const { data: products } = useApi("/products");
  const range = { date_from: values.date_from || seasonStart(), date_to: values.date_to || todayIso() };
  const { data: totals } = useApi("/harvests/totals", { ...range, branch_id: branchId });
  const columns = [
    { header: "Sana", cell: (h) => <span className="whitespace-nowrap">{formatDate(h.harvested_on)}</span> },
    {
      header: "Manba",
      cell: (h) =>
        h.hive_id ? (
          <Link to={`/hives/${h.hive_id}`} className="font-bold hover:underline">
            Uya {h.hive_code}
          </Link>
        ) : (
          <span>{h.branch_name} (umumiy)</span>
        ),
    },
    { header: "Mahsulot", cell: (h) => h.product_name },
    {
      header: "Miqdor",
      numeric: true,
      cell: (h) => (
        <span className={h.voided_at ? "text-muted line-through" : "font-bold"}>
          {formatQuantity(h.quantity)} {unitLabel(h.unit)}
        </span>
      ),
    },
    { header: "Namlik", numeric: true, secondary: true, cell: (h) => (h.moisture ? `${formatQuantity(h.moisture)}%` : "—") },
    { header: "Izoh", secondary: true, cell: (h) => h.note || "—" },
    { header: "Xodim", secondary: true, cell: (h) => h.author_name ?? "—" },
    {
      header: "Amal",
      className: "w-16",
      cell: (h) =>
        h.voided_at ? (
          <Badge>Bekor</Badge>
        ) : (
          can("harvests.manage") && (
            <Button variant="ghost" size="icon" aria-label="Bekor qilish" onClick={() => setDialog({ void: h })}>
              <Ban />
            </Button>
          )
        ),
    },
  ];
  return (
    <>
      <PageHeader
        photo="harvests.jpg"
        position="center 50%"
        title="Hosil"
        hint="Har bir yig‘im omborga avtomatik qo‘shiladi"
        actions={
          can("harvests.manage") && (
            <Button onClick={() => setDialog({ new: true })}>
              <Plus aria-hidden /> Hosilni qayd etish
            </Button>
          )
        }
      />
      {totals && totals.by_product.length > 0 && (
        <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
          {totals.by_product.slice(0, 4).map((t) => (
            <Stat
              key={t.product_id}
              label={t.product_name}
              value={`${formatQuantity(t.quantity)} ${unitLabel(t.unit)}`}
              hint={`${t.count} marta, ${formatDate(range.date_from)} dan`}
            />
          ))}
        </div>
      )}
      <FilterBar>
        <Select aria-label="Mahsulot" value={values.product_id} onChange={(e) => set("product_id", e.target.value)}>
          <option value="">Barcha mahsulotlar</option>
          {products?.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </Select>
        <Input type="date" aria-label="Boshlanish" value={values.date_from} onChange={(e) => set("date_from", e.target.value)} />
        <Input type="date" aria-label="Tugash" value={values.date_to} onChange={(e) => set("date_to", e.target.value)} />
      </FilterBar>
      <div className="grid gap-4 xl:grid-cols-[1fr_300px]">
        <Card>
          <DataTable label="Hosil" query={query} columns={columns} rowKey={(h) => h.id} empty="Hosil hali yozilmagan" onPage={setPage} />
        </Card>
        {totals && totals.top_hives.length > 0 && (
          <Card>
            <h2 className="border-b border-border px-5 py-3 font-bold">Eng sermahsul oilalar</h2>
            <ol className="p-2">
              {totals.top_hives.map((h, i) => (
                <li key={h.hive_id} className="flex justify-between gap-3 rounded-md px-3 py-2 hover:bg-surface-2/50">
                  <Link to={`/hives/${h.hive_id}`} className="font-semibold hover:underline">
                    {i + 1}. Uya {h.hive_code}
                  </Link>
                  <span className="tabular-nums">{formatQuantity(h.quantity)} kg</span>
                </li>
              ))}
            </ol>
          </Card>
        )}
      </div>
      <HarvestDialog open={!!dialog?.new} onOpenChange={(o) => !o && setDialog(null)} />
      <VoidDialog
        open={!!dialog?.void}
        onOpenChange={(o) => !o && setDialog(null)}
        title="Hosilni bekor qilish"
        text="Miqdor ombordan qaytarib olinadi. Sotilgan bo‘lsa, bekor qilib bo‘lmaydi."
        path={dialog?.void ? `/harvests/${dialog.void.id}/void` : null}
      />
    </>
  );
}
