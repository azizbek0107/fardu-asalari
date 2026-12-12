import { MoreHorizontal, ReceiptText, Undo2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Menu, MenuItem } from "@/components/ui/menu";
import { useCan } from "@/features/auth/hooks";
import { ReceiptDialog } from "@/features/payments/components/receipt-dialog";
import { RefundDialog } from "@/features/payments/components/refund-dialog";
import { formatDateTime, formatMoney } from "@/lib/format";
import { PURPOSE } from "@/lib/labels";
import { exceeds, isPositive } from "@/lib/money";
import { useApi } from "@/lib/query";

export function PaymentsTable({ params, hideMember, page, onPage }) {
  const can = useCan();
  const [localPage, setLocalPage] = useState(1);
  const [receipt, setReceipt] = useState(null);
  const [refunding, setRefunding] = useState(null);
  const query = useApi("/payments", { ...params, page: page ?? localPage });
  const columns = [
    {
      header: "Chek",
      cell: (p) => (
        <div className="tabular-nums">
          № {p.receipt_no}
          <p className="text-[13px] whitespace-nowrap text-muted">{formatDateTime(p.paid_at)}</p>
        </div>
      ),
    },
    {
      header: "Maqsad",
      secondary: true,
      cell: (p) => (
        <div>
          {PURPOSE[p.purpose]}
          {p.sale_no && ` · sotuv №${p.sale_no}`}
          {p.note && <p className="max-w-64 truncate text-[13px] text-muted">{p.note}</p>}
        </div>
      ),
    },
    { header: "Usul", cell: (p) => p.method_name, secondary: true },
    { header: "Kassir", cell: (p) => p.cashier_name ?? "—", secondary: true },
    {
      header: "Summa",
      numeric: true,
      cell: (p) => (
        <div className="whitespace-nowrap">
          {p.kind === "REFUND" ? (
            <span className="font-bold text-danger">−{formatMoney(p.amount)}</span>
          ) : (
            <span className="font-bold">{formatMoney(p.amount)}</span>
          )}
          {p.kind === "REFUND" && (
            <p>
              <Badge tone="danger">Qaytarish</Badge>
            </p>
          )}
          {isPositive(p.refunded_amount) && (
            <p className="text-[13px] text-muted">qaytarilgan {formatMoney(p.refunded_amount)}</p>
          )}
        </div>
      ),
    },
    {
      header: "Amallar",
      className: "w-12",
      cell: (p) => (
        <Menu
          label={`Chek ${p.receipt_no} amallari`}
          trigger={
            <Button variant="ghost" size="icon">
              <MoreHorizontal />
            </Button>
          }
        >
          <MenuItem onSelect={() => setReceipt(p.id)}>
            <ReceiptText /> Chekni ko‘rish
          </MenuItem>
          {can("payments.refund") && p.kind === "PAYMENT" && exceeds(p.amount, p.refunded_amount) && (
            <MenuItem onSelect={() => setRefunding(p)} danger>
              <Undo2 /> Qaytarish
            </MenuItem>
          )}
        </Menu>
      ),
    },
  ];
  if (!hideMember) {
    columns.splice(1, 0, {
      header: "Mijoz",
      cell: (p) =>
        p.customer_id ? (
          <Link to={`/customers/${p.customer_id}`} className="font-semibold hover:underline">
            {p.customer_name}
          </Link>
        ) : (
          <span className="text-muted">Chakana xaridor</span>
        ),
    });
  }
  return (
    <>
      <DataTable
        label="To‘lovlar"
        query={query}
        columns={columns}
        rowKey={(p) => p.id}
        empty="To‘lov topilmadi"
        onPage={onPage ?? setLocalPage}
      />
      <ReceiptDialog paymentId={receipt} onClose={() => setReceipt(null)} />
      <RefundDialog payment={refunding} onClose={() => setRefunding(null)} />
    </>
  );
}
