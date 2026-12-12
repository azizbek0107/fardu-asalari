import { ShoppingBasket } from "lucide-react";
import { useState } from "react";
import { FilterBar, PageHeader } from "@/components/common/page";
import { SearchInput } from "@/components/common/search-input";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Checkbox, Input, Select } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { SaleDialog } from "@/features/sales/components/sale-dialog";
import { SalesTable } from "@/features/sales/components/sales-table";
import { useFilters } from "@/hooks/use-filters";
import { useApi } from "@/lib/query";

export function SalesPage() {
  const can = useCan();
  const branchId = useBranchId();
  const [selling, setSelling] = useState(false);
  const { values, page, set, setPage } = useFilters(["search", "product_id", "has_debt", "date_from", "date_to"]);
  const { data: products } = useApi("/products");
  return (
    <>
      <PageHeader
        photo="products.jpg"
        position="center 55%"
        title="Sotuvlar"
        hint="Har bir sotuv ombordan avtomatik chiqariladi"
        actions={
          can("sales.create") && (
            <Button onClick={() => setSelling(true)}>
              <ShoppingBasket aria-hidden /> Yangi sotuv
            </Button>
          )
        }
      />
      <FilterBar>
        <SearchInput value={values.search} onChange={(v) => set("search", v)} placeholder="Mijoz yoki sotuv raqami" />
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
        <Checkbox
          label="Faqat nasiyalar"
          checked={values.has_debt === "true"}
          onChange={(e) => set("has_debt", e.target.checked ? "true" : "")}
        />
      </FilterBar>
      <Card>
        <SalesTable params={{ ...values, branch_id: branchId }} page={page} onPage={setPage} />
      </Card>
      <SaleDialog open={selling} onOpenChange={setSelling} />
    </>
  );
}
