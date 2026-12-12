import { format, parseISO, startOfMonth, startOfYear, subDays } from "date-fns";
import { Download } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Chart, compactNumber } from "@/components/common/charts";
import { FilterBar, PageHeader, Stat } from "@/components/common/page";
import { ScrollRegion } from "@/components/common/scroll-region";
import { ErrorState, LoadingRows } from "@/components/common/states";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/inputs";
import { Tabs } from "@/components/ui/tabs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { usePaymentMethods } from "@/features/payments/hooks";
import { useFilters } from "@/hooks/use-filters";
import { api, toApiError } from "@/lib/api";
import { formatMoney, formatQuantity } from "@/lib/format";
import { EXPENSE_CATEGORY, GROUP_BY, unitLabel } from "@/lib/labels";
import { useApi } from "@/lib/query";

const iso = (d) => format(d, "yyyy-MM-dd");

const RANGES = [
  { label: "Bugun", from: () => new Date(), group: "day" },
  { label: "7 kun", from: () => subDays(new Date(), 6), group: "day" },
  { label: "Shu oy", from: () => startOfMonth(new Date()), group: "day" },
  { label: "Shu yil", from: () => startOfYear(new Date()), group: "month" },
];

function periodLabel(group) {
  const pattern = group === "year" ? "yyyy" : group === "month" ? "MM.yyyy" : "dd.MM";
  return (value) => format(parseISO(value), pattern);
}

const SimpleTable = ({ headers, rows }) => (
  <ScrollRegion label={headers.join(", ")}>
    <table className="w-full">
      <thead>
        <tr className="border-b border-border text-[13px] text-muted">
          {headers.map((h, i) => (
            <th key={h} scope="col" className={`px-5 py-2.5 font-semibold ${i === 0 ? "text-left" : "text-right"}`}>
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row[0]} className="border-b border-border last:border-0">
            {row.map((cell, i) => (
              <td key={i} className={`px-5 py-2.5 ${i === 0 ? "font-semibold" : "text-right tabular-nums"}`}>
                {cell}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
    {rows.length === 0 && <p className="px-5 py-6 text-center text-muted">Ma’lumot yo‘q</p>}
  </ScrollRegion>
);

function Financial({ params }) {
  const { data, error, refetch } = useApi("/reports/financial", params);
  if (error && !data) return <ErrorState message={error.message} onRetry={() => void refetch()} />;
  if (!data) return <LoadingRows />;
  const s = data.summary;
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Stat label="Tushum" value={formatMoney(s.revenue)} hint={`${s.payment_count} ta to‘lov`} />
        <Stat label="Qaytarilgan" value={formatMoney(s.refunds)} />
        <Stat label="Xarajat" value={formatMoney(s.expenses)} />
        <Stat label="Foyda" value={formatMoney(s.profit)} />
        <Stat label="Mijozlar qarzi (hozir)" value={formatMoney(s.outstanding_debt)} />
      </div>
      <Card>
        <CardHeader title="Tushum va xarajat" />
        <CardBody>
          <Chart
            title="Tushum va xarajat"
            kind="bar"
            height={300}
            data={data.series.map((p) => ({ period: p.period, revenue: p.revenue, expenses: p.expenses }))}
            x="period"
            formatX={periodLabel(params.group_by)}
            formatY={compactNumber}
            formatValue={formatMoney}
            series={[
              { key: "revenue", label: "Tushum", color: "var(--chart-1)" },
              { key: "expenses", label: "Xarajat", color: "var(--chart-2)" },
            ]}
          />
        </CardBody>
      </Card>
      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader title="To‘lov usullari" />
          <SimpleTable
            headers={["Usul", "Soni", "Tushum"]}
            rows={data.by_method.map((m) => [m.name, m.count, formatMoney(m.revenue)])}
          />
        </Card>
        <Card>
          <CardHeader title="Kassirlar" />
          <SimpleTable
            headers={["Kassir", "Soni", "Qaytarish", "Tushum"]}
            rows={data.by_cashier.map((c) => [c.name, c.count, formatMoney(c.refunds), formatMoney(c.revenue)])}
          />
        </Card>
        <Card>
          <CardHeader title="Xarajat turlari" />
          <SimpleTable
            headers={["Turi", "Soni", "Summa"]}
            rows={data.by_expense_category.map((e) => [EXPENSE_CATEGORY[e.category], e.count, formatMoney(e.amount)])}
          />
        </Card>
      </div>
    </div>
  );
}

function Production({ params }) {
  const { data, error, refetch } = useApi("/reports/production", params);
  if (error && !data) return <ErrorState message={error.message} onRetry={() => void refetch()} />;
  if (!data) return <LoadingRows />;
  const s = data.summary;
  const label = periodLabel(params.group_by);
  const kg = (v) => `${formatQuantity(String(v))} kg`;
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-6">
        <Stat label="Olingan asal" value={kg(s.honey_kg)} hint={`${s.harvest_count} marta`} />
        <Stat label="Ko‘riklar" value={s.inspections} />
        <Stat label="Davolash" value={s.treatments} />
        <Stat label="Sotuvlar" value={s.sales_count} />
        <Stat label="Sotuv summasi" value={formatMoney(s.sales_amount)} />
        <Stat label="Yangi mijozlar" value={s.new_customers} />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Asal: olingan va sotilgan (kg)" />
          <CardBody>
            <Chart
              title="Asal: olingan va sotilgan"
              kind="bar"
              data={data.series.map((p) => ({ period: p.period, honey: p.honey_kg, sold: p.sold_kg }))}
              x="period"
              formatX={label}
              formatY={compactNumber}
              formatValue={kg}
              series={[
                { key: "honey", label: "Olingan", color: "var(--chart-1)" },
                { key: "sold", label: "Sotilgan", color: "var(--chart-2)" },
              ]}
            />
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Sotuv summasi" />
          <CardBody>
            <Chart
              title="Sotuv summasi"
              kind="line"
              data={data.series.map((p) => ({ period: p.period, amount: p.sales_amount }))}
              x="period"
              formatX={label}
              formatY={compactNumber}
              formatValue={formatMoney}
              series={[{ key: "amount", label: "Sotuv", color: "var(--chart-1)" }]}
            />
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Ko‘riklar soni" />
          <CardBody>
            <Chart
              title="Ko‘riklar soni"
              kind="bar"
              data={data.series.map((p) => ({ period: p.period, inspections: p.inspections }))}
              x="period"
              formatX={label}
              formatY={compactNumber}
              series={[{ key: "inspections", label: "Ko‘rik", color: "var(--chart-2)" }]}
            />
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Pasekalar unumdorligi" />
          <SimpleTable
            headers={["Paseka", "Oilalar", "Asal", "1 oilaga"]}
            rows={data.by_branch.map((b) => [b.name, b.live_hives, kg(b.honey_kg), kg(b.honey_per_hive)])}
          />
        </Card>
      </div>
      <Card>
        <CardHeader title="Mahsulotlar bo‘yicha" />
        <SimpleTable
          headers={["Mahsulot", "Olingan", "Sotilgan", "Summa", "Qoldiq"]}
          rows={data.by_product.map((p) => [
            p.name,
            `${formatQuantity(p.harvested)} ${unitLabel(p.unit)}`,
            `${formatQuantity(p.sold)} ${unitLabel(p.unit)}`,
            formatMoney(p.sales_amount),
            `${formatQuantity(p.stock)} ${unitLabel(p.unit)}`,
          ])}
        />
      </Card>
    </div>
  );
}

export function ReportsPage() {
  const can = useCan();
  const branchId = useBranchId();
  const { values, set, setMany } = useFilters([
    "date_from",
    "date_to",
    "group_by",
    "cashier_id",
    "method_id",
    "product_id",
  ]);
  const [exporting, setExporting] = useState(false);
  const { data: methods } = usePaymentMethods();
  const { data: products } = useApi("/products");
  const users = useApi("/users", { page_size: 100 }, { enabled: can("users.manage") });
  const params = {
    ...values,
    date_from: values.date_from || iso(startOfMonth(new Date())),
    date_to: values.date_to || iso(new Date()),
    group_by: values.group_by || "day",
    branch_id: branchId,
  };
  const exportCsv = async () => {
    setExporting(true);
    try {
      const { group_by: _, ...query } = params;
      const url = URL.createObjectURL(await api.blob("/reports/payments.csv", query));
      const link = document.createElement("a");
      link.href = url;
      link.download = `tolovlar_${params.date_from}_${params.date_to}.csv`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      toast.error(toApiError(error).message);
    } finally {
      setExporting(false);
    }
  };
  return (
    <>
      <PageHeader
        title="Hisobotlar"
        actions={
          <Button variant="outline" onClick={() => void exportCsv()} loading={exporting}>
            <Download aria-hidden /> To‘lovlar (CSV)
          </Button>
        }
      />
      <FilterBar>
        <div className="flex flex-wrap gap-1" role="group" aria-label="Tayyor davrlar">
          {RANGES.map((r) => (
            <Button
              key={r.label}
              variant="outline"
              onClick={() => setMany({ date_from: iso(r.from()), date_to: iso(new Date()), group_by: r.group })}
            >
              {r.label}
            </Button>
          ))}
        </div>
        <Input
          type="date"
          aria-label="Sanadan"
          value={params.date_from}
          onChange={(e) => set("date_from", e.target.value)}
        />
        <Input
          type="date"
          aria-label="Sanagacha"
          value={params.date_to}
          onChange={(e) => set("date_to", e.target.value)}
        />
        <Select aria-label="Guruhlash" value={params.group_by} onChange={(e) => set("group_by", e.target.value)}>
          {Object.entries(GROUP_BY).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
        <Select aria-label="To‘lov usuli" value={values.method_id} onChange={(e) => set("method_id", e.target.value)}>
          <option value="">Barcha usullar</option>
          {methods?.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </Select>
        <Select aria-label="Mahsulot" value={values.product_id} onChange={(e) => set("product_id", e.target.value)}>
          <option value="">Barcha mahsulotlar</option>
          {products?.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </Select>
        {users.data && (
          <Select aria-label="Xodim" value={values.cashier_id} onChange={(e) => set("cashier_id", e.target.value)}>
            <option value="">Barcha xodimlar</option>
            {users.data.items.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name}
              </option>
            ))}
          </Select>
        )}
      </FilterBar>
      <Tabs
        label="Hisobot turi"
        items={[
          { value: "financial", label: "Moliya", content: <Financial params={params} /> },
          { value: "production", label: "Ishlab chiqarish va savdo", content: <Production params={params} /> },
        ]}
      />
    </>
  );
}
