import { Ban } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useCan } from "@/features/auth/hooks";
import { VoidDialog } from "@/features/inspections/void-dialog";
import { formatDate, formatMoney, formatQuantity } from "@/lib/format";
import { SALE_STATUS, unitLabel } from "@/lib/labels";
import { isPositive } from "@/lib/money";
import { useApi } from "@/lib/query";

export function SalesTable({ params, hideCustomer, page, onPage }) {
  const can = useCan();
  const [localPage, setLocalPage] = useState(1);
  const [cancelling, setCancelling] = useState(null);
  const query = useApi("/sales", { ...params, page: page ?? localPage });
  const columns = [
    {
      header: "Sotuv",
      cell: (s) => (
        <div className="tabular-nums">
          № {s.sale_no}
          <p className="text-[13px] whitespace-nowrap text-muted">{formatDate(s.sold_on)}</p>
        </div>
      ),
    },
    {
      header: "Mahsulotlar",
      cell: (s) => (
        <ul className="text-[13px]">
          {s.items.map((i) => (
            <li key={i.product_id}>
              {i.product_name}: {formatQuantity(i.quantity)} {unitLabel(i.unit)}
            </li>
          ))}
        </ul>
      ),
    },
    {
      header: "Summa",
      numeric: true,
      cell: (s) => (
        <div className="whitespace-nowrap">
          <span className={s.status === "CANCELLED" ? "text-muted line-through" : "font-bold"}>{formatMoney(s.total)}</span>
          {isPositive(s.discount) && <p className="text-[13px] text-muted">chegirma {formatMoney(s.discount)}</p>}
        </div>
      ),
    },
    {
      header: "Holat",
      cell: (s) =>
        s.status === "CANCELLED" ? (
          <Badge tone={SALE_STATUS.CANCELLED.tone}>{SALE_STATUS.CANCELLED.label}</Badge>
        ) : isPositive(s.balance) ? (
          <Badge tone="danger">Qarz {formatMoney(s.balance)}</Badge>
        ) : (
          <Badge tone="success">To‘langan</Badge>
        ),
    },
    { header: "Sotuvchi", secondary: true, cell: (s) => s.seller_name ?? "—" },
    {
      header: "Amal",
      className: "w-16",
      cell: (s) =>
        can("sales.cancel") &&
        s.status !== "CANCELLED" && (
          <Button variant="ghost" size="icon" aria-label={`Sotuv ${s.sale_no}: bekor qilish`} onClick={() => setCancelling(s)}>
            <Ban />
          </Button>
        ),
    },
  ];
  if (!hideCustomer) {
    columns.splice(1, 0, {
      header: "Mijoz",
      cell: (s) =>
        s.customer_id ? (
          <Link to={`/customers/${s.customer_id}`} className="font-semibold hover:underline">
            {s.customer_name}
          </Link>
        ) : (
          <span className="text-muted">Chakana</span>
        ),
    });
  }
  return (
    <>
      <DataTable label="Sotuvlar" query={query} columns={columns} rowKey={(s) => s.id} empty="Sotuv topilmadi" onPage={onPage ?? setLocalPage} />
      <VoidDialog
        open={cancelling !== null}
        onOpenChange={(o) => !o && setCancelling(null)}
        title={cancelling ? `Sotuv №${cancelling.sale_no}ni bekor qilish` : ""}
        text="Mahsulot omborga qaytadi. To‘lov bo‘lsa, avval uni To‘lovlar bo‘limida qaytaring."
        path={cancelling ? `/sales/${cancelling.id}/cancel` : null}
      />
    </>
  );
}
