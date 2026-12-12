import { ArrowLeft, CreditCard, Pencil, ShoppingBasket, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { PageHeader, Stat } from "@/components/common/page";
import { ErrorState, Skeleton } from "@/components/common/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Confirm } from "@/components/ui/confirm";
import { Tabs } from "@/components/ui/tabs";
import { useCan } from "@/features/auth/hooks";
import { CustomerFormDialog } from "@/features/customers/components/customer-form-dialog";
import { PaymentDialog } from "@/features/payments/components/payment-dialog";
import { PaymentsTable } from "@/features/payments/components/payments-table";
import { SaleDialog } from "@/features/sales/components/sale-dialog";
import { SalesTable } from "@/features/sales/components/sales-table";
import { api } from "@/lib/api";
import { formatDate, formatMoney, formatPhone } from "@/lib/format";
import { CUSTOMER_KIND } from "@/lib/labels";
import { isPositive } from "@/lib/money";
import { useApi, useApiMutation } from "@/lib/query";

export function CustomerProfilePage() {
  const { customerId } = useParams();
  const can = useCan();
  const navigate = useNavigate();
  const [dialog, setDialog] = useState(null);
  const { data: c, error, refetch } = useApi(`/customers/${customerId}`);
  const remove = useApiMutation({
    fn: () => api.delete(`/customers/${customerId}`),
    success: "Mijoz o‘chirildi",
    onSuccess: () => void navigate("/customers"),
  });
  if (error && !c) return <ErrorState message={error.message} onRetry={() => void refetch()} />;
  if (!c) return <Skeleton className="h-64" />;
  const close = () => setDialog(null);
  return (
    <>
      <Button asChild variant="ghost" size="sm" className="mb-2">
        <Link to="/customers">
          <ArrowLeft aria-hidden /> Mijozlar
        </Link>
      </Button>
      <PageHeader
        title={c.full_name}
        hint={`${c.code} · ${formatPhone(c.phone)} · ${CUSTOMER_KIND[c.kind]}${c.company ? ` · ${c.company}` : ""}`}
        actions={
          <>
            {can("sales.create") && (
              <Button onClick={() => setDialog("sale")}>
                <ShoppingBasket aria-hidden /> Sotuv
              </Button>
            )}
            {can("payments.create") && isPositive(c.debt) && (
              <Button variant="outline" onClick={() => setDialog("pay")}>
                <CreditCard aria-hidden /> Qarzni to‘lash
              </Button>
            )}
            {can("customers.manage") && (
              <Button variant="ghost" onClick={() => setDialog("edit")}>
                <Pencil aria-hidden /> Tahrirlash
              </Button>
            )}
            {can("customers.delete") && (
              <Button variant="ghost" size="icon" aria-label="O‘chirish" onClick={() => setDialog("delete")}>
                <Trash2 />
              </Button>
            )}
          </>
        }
      />
      <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Qarz" value={formatMoney(c.debt)} />
        <Stat label="Jami xaridlar" value={formatMoney(c.purchases)} />
        <Stat label="Oxirgi xarid" value={formatDate(c.last_purchase_on)} />
        <Stat
          label="Nasiya"
          value={c.status === "BLOCKED" ? <Badge tone="danger">Yopiq</Badge> : <Badge tone="success">Ruxsat</Badge>}
          hint={`Ro‘yxatda: ${formatDate(c.registered_on)}`}
        />
      </div>
      {(c.address || c.notes) && (
        <Card className="mb-4">
          <CardBody>
            {c.address && <p>Manzil: {c.address}</p>}
            {c.notes && <p className="mt-1 whitespace-pre-line text-muted">{c.notes}</p>}
          </CardBody>
        </Card>
      )}
      <Card>
        <CardBody>
          <Tabs
            label="Tarix"
            items={[
              ...(can("sales.read") ? [{ value: "sales", label: "Sotuvlar", content: <SalesTable params={{ customer_id: c.id }} hideCustomer /> }] : []),
              ...(can("payments.read")
                ? [{ value: "payments", label: "To‘lovlar", content: <PaymentsTable params={{ customer_id: c.id }} hideMember /> }]
                : []),
            ]}
          />
        </CardBody>
      </Card>
      <CustomerFormDialog open={dialog === "edit"} onOpenChange={(o) => !o && close()} customer={c} />
      <SaleDialog open={dialog === "sale"} onOpenChange={(o) => !o && close()} customer={c} />
      <PaymentDialog open={dialog === "pay"} onOpenChange={(o) => !o && close()} customer={c} />
      <Confirm
        open={dialog === "delete"}
        onOpenChange={(o) => !o && close()}
        title="Mijozni o‘chirish"
        text="Sotuv va to‘lov tarixi saqlanib qoladi. Qarzi bor mijoz o‘chirilmaydi."
        confirmLabel="O‘chirish"
        loading={remove.isPending}
        onConfirm={() => remove.mutate()}
      />
    </>
  );
}
