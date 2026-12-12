import { format, parseISO } from "date-fns";
import { Link } from "react-router";
import { Chart, compactNumber } from "@/components/common/charts";
import { PageHeader, Stat } from "@/components/common/page";
import { EmptyState, ErrorState, Skeleton } from "@/components/common/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { useBranchId, useCan, useMe } from "@/features/auth/hooks";
import { formatDate, formatMoney, formatQuantity } from "@/lib/format";
import { useApi } from "@/lib/query";

const day = (iso) => format(parseISO(iso), "dd.MM");
const kg = (v) => `${formatQuantity(String(v))} kg`;

function AttentionCard({ branchId }) {
  const query = useApi("/hives", { attention: "OVERDUE", branch_id: branchId, page_size: 6 });
  return (
    <Card className="min-h-[300px]">
      <CardHeader
        title="Ko‘rigi kechikkan uyalar"
        actions={
          <Button asChild variant="ghost" size="sm">
            <Link to="/hives?attention=OVERDUE">Hammasi</Link>
          </Button>
        }
      />
      {query.data?.items.length === 0 && <EmptyState title="Hamma uyalar o‘z vaqtida ko‘rilgan" />}
      <ul>
        {query.data?.items.map((h) => (
          <li key={h.id} className="flex items-center justify-between gap-3 border-b border-border px-5 py-2.5 last:border-0">
            <Link to={`/hives/${h.id}`} className="font-semibold hover:underline">
              Uya {h.code} <span className="font-normal text-muted">· {h.branch_name}</span>
            </Link>
            <span className="text-[13px] whitespace-nowrap text-muted">
              {h.last_inspected_on ? `${h.days_since_inspection} kun oldin` : "ko‘rilmagan"}
            </span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function RecentHarvests({ branchId }) {
  const query = useApi("/harvests", { page_size: 6, branch_id: branchId });
  return (
    <Card className="min-h-[300px]">
      <CardHeader
        title="Oxirgi hosil"
        actions={
          <Button asChild variant="ghost" size="sm">
            <Link to="/harvests">Hammasi</Link>
          </Button>
        }
      />
      {query.data?.items.length === 0 && <EmptyState title="Hali hosil yozilmagan" />}
      <ul>
        {query.data?.items.map((h) => (
          <li key={h.id} className="flex items-center justify-between gap-3 border-b border-border px-5 py-2.5 last:border-0">
            <span className="truncate">
              <span className="font-semibold">{h.product_name}</span>
              <span className="text-muted"> · {h.hive_code ? `uya ${h.hive_code}` : h.branch_name}</span>
            </span>
            <span className="flex items-center gap-2 text-[13px] text-muted tabular-nums">
              <Badge tone="success">{formatQuantity(h.quantity)}</Badge>
              {formatDate(h.harvested_on)}
            </span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function DashboardPage() {
  const branchId = useBranchId();
  const can = useCan();
  const { data: me } = useMe();
  const { data, error, refetch } = useApi("/dashboard", { branch_id: branchId }, { refetchInterval: 60_000 });
  if (error && !data) return <ErrorState message={error.message} onRetry={() => void refetch()} />;
  return (
    <>
      <PageHeader
        photo="dashboard.jpg"
        position="center 50%"
        title={`Salom, ${me?.full_name ?? ""}`}
        hint={format(new Date(), "dd.MM.yyyy")}
        actions={
          <>
            {can("inspections.create") && (
              <Button asChild variant="outline">
                <Link to="/inspections">Ko‘rik yozish</Link>
              </Button>
            )}
            {can("sales.create") && (
              <Button asChild variant="accent">
                <Link to="/sales">Sotuv</Link>
              </Button>
            )}
          </>
        }
      />
      {!data ? (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4" role="status" aria-label="Yuklanmoqda">
          {Array.from({ length: 8 }, (_, i) => (
            <Skeleton key={i} className="h-26" />
          ))}
          {/* The two chart cards: reserving their height keeps the cards below from jumping. */}
          <Skeleton className="col-span-2 mt-1 h-[366px]" />
          <Skeleton className="col-span-2 mt-1 hidden h-[366px] lg:block" />
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Tirik ari oilalari" value={data.live_hives} hint={`Onasiz ${data.queenless_hives}, kuchsiz ${data.weak_hives}`} />
            <Stat label="Ko‘rigi kechikkan" value={data.overdue_inspections} hint={`Bugun ${data.inspections_today} ko‘rik`} />
            <Stat label="Davolanmoqda" value={data.hives_under_treatment} hint="Asal olinmaydigan uyalar" />
            <Stat label="Omborda asal" value={kg(data.honey_stock_kg)} hint={data.low_stock_products ? `${data.low_stock_products} mahsulot kam qoldi` : undefined} />
            <Stat label="Shu oy hosil" value={kg(data.honey_kg_month)} hint={`Mavsum: ${kg(data.honey_kg_season)}`} />
            {data.today_revenue !== null && (
              <Stat label="Bugungi tushum" value={formatMoney(data.today_revenue)} hint={`${data.sales_today} ta sotuv`} />
            )}
            {data.month_profit !== null && (
              <Stat label="Oylik foyda" value={formatMoney(data.month_profit)} hint={`Tushum ${formatMoney(data.month_revenue)}`} />
            )}
            {data.outstanding_debt !== null && <Stat label="Mijozlar qarzi" value={formatMoney(data.outstanding_debt)} />}
          </div>
          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader title="Hosil, 14 kun (kg)" />
              <CardBody>
                <Chart
                  title="Oxirgi 14 kunlik hosil"
                  kind="bar"
                  data={data.last_days.map((d) => ({ day: d.day, honey: d.honey_kg }))}
                  x="day"
                  formatX={day}
                  formatY={compactNumber}
                  formatValue={kg}
                  series={[{ key: "honey", label: "Asal", color: "var(--chart-1)" }]}
                />
              </CardBody>
            </Card>
            {data.today_revenue !== null && (
              <Card>
                <CardHeader title="Tushum, 14 kun" />
                <CardBody>
                  <Chart
                    title="Oxirgi 14 kunlik tushum"
                    data={data.last_days.map((d) => ({ day: d.day, revenue: d.revenue ?? "0" }))}
                    x="day"
                    formatX={day}
                    formatY={compactNumber}
                    formatValue={formatMoney}
                    series={[{ key: "revenue", label: "Tushum", color: "var(--chart-2)" }]}
                  />
                </CardBody>
              </Card>
            )}
          </div>
        </>
      )}
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        {can("hives.read") && <AttentionCard branchId={branchId} />}
        {can("harvests.read") && <RecentHarvests branchId={branchId} />}
      </div>
    </>
  );
}
