import { UserPlus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { FilterBar, PageHeader } from "@/components/common/page";
import { SearchInput } from "@/components/common/search-input";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Checkbox, Select } from "@/components/ui/inputs";
import { useCan } from "@/features/auth/hooks";
import { CustomerFormDialog } from "@/features/customers/components/customer-form-dialog";
import { useFilters } from "@/hooks/use-filters";
import { formatDate, formatMoney, formatPhone } from "@/lib/format";
import { CUSTOMER_KIND, CUSTOMER_STATUS } from "@/lib/labels";
import { isPositive } from "@/lib/money";
import { useApi } from "@/lib/query";

const columns = [
  {
    header: "Mijoz",
    cell: (c) => (
      <div>
        <Link to={`/customers/${c.id}`} className="font-bold hover:underline">
          {c.full_name}
        </Link>
        <p className="text-[13px] text-muted">
          {c.code}
          {c.company && ` · ${c.company}`}
        </p>
      </div>
    ),
  },
  { header: "Telefon", secondary: true, cell: (c) => <span className="whitespace-nowrap">{formatPhone(c.phone)}</span> },
  {
    header: "Turi",
    cell: (c) => (
      <span className="flex flex-wrap gap-1">
        <Badge tone={c.kind === "RETAIL" ? "neutral" : "info"}>{CUSTOMER_KIND[c.kind]}</Badge>
        {c.status === "BLOCKED" && <Badge tone={CUSTOMER_STATUS.BLOCKED.tone}>{CUSTOMER_STATUS.BLOCKED.label}</Badge>}
      </span>
    ),
  },
  { header: "Xaridlar", numeric: true, secondary: true, cell: (c) => formatMoney(c.purchases) },
  { header: "Oxirgi xarid", secondary: true, cell: (c) => formatDate(c.last_purchase_on) },
  {
    header: "Qarz",
    numeric: true,
    cell: (c) =>
      isPositive(c.debt) ? <span className="font-bold text-danger">{formatMoney(c.debt)}</span> : <span className="text-muted">—</span>,
  },
];

export function CustomersPage() {
  const can = useCan();
  const navigate = useNavigate();
  const [creating, setCreating] = useState(false);
  const { values, page, set, setPage } = useFilters(["search", "kind", "has_debt", "sort"]);
  const query = useApi("/customers", { ...values, sort: values.sort || "-created_at", page });
  return (
    <>
      <PageHeader
        photo="products.jpg"
        position="center 55%"
        title="Mijozlar"
        hint={query.data && `${query.data.total} ta mijoz`}
        actions={
          can("customers.manage") && (
            <Button onClick={() => setCreating(true)}>
              <UserPlus aria-hidden /> Yangi mijoz
            </Button>
          )
        }
      />
      <FilterBar>
        <SearchInput value={values.search} onChange={(v) => set("search", v)} placeholder="Ism, telefon, kod yoki do‘kon" />
        <Select aria-label="Turi" value={values.kind} onChange={(e) => set("kind", e.target.value)}>
          <option value="">Barcha turlar</option>
          {Object.entries(CUSTOMER_KIND).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
        <Select aria-label="Saralash" value={values.sort} onChange={(e) => set("sort", e.target.value)}>
          <option value="">Avval yangilari</option>
          <option value="full_name">Ism bo‘yicha</option>
          <option value="-purchases">Eng ko‘p xarid qilganlar</option>
          <option value="-debt">Eng katta qarz</option>
        </Select>
        <Checkbox
          label="Faqat qarzdorlar"
          checked={values.has_debt === "true"}
          onChange={(e) => set("has_debt", e.target.checked ? "true" : "")}
        />
      </FilterBar>
      <Card>
        <DataTable
          label="Mijozlar ro‘yxati"
          query={query}
          columns={columns}
          rowKey={(c) => c.id}
          empty="Mijoz topilmadi"
          emptyText="Qidiruv yoki filtrni o‘zgartiring."
          onPage={setPage}
        />
      </Card>
      <CustomerFormDialog open={creating} onOpenChange={setCreating} onSaved={(c) => void navigate(`/customers/${c.id}`)} />
    </>
  );
}
