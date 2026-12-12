import { Plus } from "lucide-react";
import { useState } from "react";
import { FilterBar, PageHeader } from "@/components/common/page";
import { SearchInput } from "@/components/common/search-input";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { PaymentDialog } from "@/features/payments/components/payment-dialog";
import { PaymentsTable } from "@/features/payments/components/payments-table";
import { usePaymentMethods } from "@/features/payments/hooks";
import { useFilters } from "@/hooks/use-filters";

export function PaymentsPage() {
  const can = useCan();
  const branchId = useBranchId();
  const [creating, setCreating] = useState(false);
  const { data: methods } = usePaymentMethods();
  const { values, page, set, setPage } = useFilters(["search", "method_id", "kind", "date_from", "date_to"]);
  return (
    <>
      <PageHeader
        title="To‘lovlar"
        actions={
          can("payments.create") && (
            <Button onClick={() => setCreating(true)}>
              <Plus aria-hidden /> To‘lov qabul qilish
            </Button>
          )
        }
      />
      <FilterBar>
        <SearchInput value={values.search} onChange={(v) => set("search", v)} placeholder="Mijoz yoki chek raqami" />
        <Select aria-label="To‘lov usuli" value={values.method_id} onChange={(e) => set("method_id", e.target.value)}>
          <option value="">Barcha usullar</option>
          {methods?.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </Select>
        <Select aria-label="Turi" value={values.kind} onChange={(e) => set("kind", e.target.value)}>
          <option value="">To‘lov va qaytarish</option>
          <option value="PAYMENT">To‘lovlar</option>
          <option value="REFUND">Qaytarishlar</option>
        </Select>
        <Input
          type="date"
          aria-label="Sanadan"
          value={values.date_from}
          onChange={(e) => set("date_from", e.target.value)}
        />
        <Input
          type="date"
          aria-label="Sanagacha"
          value={values.date_to}
          onChange={(e) => set("date_to", e.target.value)}
        />
      </FilterBar>
      <Card>
        <PaymentsTable params={{ ...values, branch_id: branchId }} page={page} onPage={setPage} />
      </Card>
      <PaymentDialog open={creating} onOpenChange={setCreating} />
    </>
  );
}
