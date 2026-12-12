import { Check, CheckCheck, Copy } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { toast } from "sonner";
import { PageHeader } from "@/components/common/page";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/inputs";
import { Tabs } from "@/components/ui/tabs";
import { useCan } from "@/features/auth/hooks";
import { api } from "@/lib/api";
import { formatDateTime, formatPhone } from "@/lib/format";
import { useApi, useApiMutation } from "@/lib/query";

const SEVERITY = { INFO: "info", WARNING: "warning", CRITICAL: "danger" };

function Feed() {
  const [page, setPage] = useState(1);
  const [unread, setUnread] = useState("");
  const query = useApi("/notifications", { page, unread_only: unread });
  const readAll = useApiMutation({
    fn: () => api.post("/notifications/read-all"),
    success: "Hammasi o‘qilgan deb belgilandi",
  });
  const read = useApiMutation({ fn: (id) => api.post(`/notifications/${id}/read`) });
  const columns = [
    {
      header: "Xabar",
      cell: (n) => (
        <div className={n.is_read ? "text-muted" : "font-semibold"}>
          <Badge tone={SEVERITY[n.severity]}>{n.title}</Badge>
          <p className="mt-1">
            {n.hive_id || n.customer_id ? (
              <Link
                to={n.hive_id ? `/hives/${n.hive_id}` : `/customers/${n.customer_id}`}
                className="hover:underline"
                onClick={() => !n.is_read && read.mutate(n.id)}
              >
                {n.body}
              </Link>
            ) : (
              n.body
            )}
          </p>
        </div>
      ),
    },
    {
      header: "Vaqt",
      cell: (n) => <span className="whitespace-nowrap text-muted">{formatDateTime(n.created_at)}</span>,
    },
    {
      header: "Amallar",
      className: "w-12",
      cell: (n) =>
        !n.is_read && (
          <Button variant="ghost" size="icon" aria-label="O‘qilgan deb belgilash" onClick={() => read.mutate(n.id)}>
            <Check />
          </Button>
        ),
    },
  ];
  return (
    <Card>
      <div className="flex justify-between gap-2 border-b border-border p-3">
        <Select
          aria-label="Ko‘rinish"
          className="w-auto"
          value={unread}
          onChange={(e) => {
            setUnread(e.target.value);
            setPage(1);
          }}
        >
          <option value="">Hammasi</option>
          <option value="true">O‘qilmagan</option>
        </Select>
        <Button variant="outline" onClick={() => readAll.mutate()} loading={readAll.isPending}>
          <CheckCheck aria-hidden /> Hammasini o‘qish
        </Button>
      </div>
      <DataTable
        label="Bildirishnomalar"
        query={query}
        columns={columns}
        rowKey={(n) => n.id}
        empty="Bildirishnoma yo‘q"
        onPage={setPage}
      />
    </Card>
  );
}

function Reminders() {
  const [page, setPage] = useState(1);
  const query = useApi("/notifications/reminders", { page });
  const log = useApiMutation({
    fn: (r) => api.post(`/notifications/reminders/${r.customer.id}`, { message: r.suggested_message }),
    success: "Eslatma qayd etildi",
  });
  const copy = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      toast.success("Matn nusxalandi");
    } catch {
      toast.error("Nusxalab bo‘lmadi");
    }
  };
  const columns = [
    {
      header: "Mijoz",
      cell: (r) => (
        <div>
          <Link to={`/customers/${r.customer.id}`} className="font-bold hover:underline">
            {r.customer.full_name}
          </Link>
          <p>
            <a href={`tel:${r.customer.phone}`} className="text-[13px] whitespace-nowrap text-muted hover:underline">
              {formatPhone(r.customer.phone)}
            </a>
          </p>
        </div>
      ),
    },
    { header: "Tayyor matn", secondary: true, cell: (r) => <p className="max-w-xl">{r.suggested_message}</p> },
    {
      header: "Oxirgi eslatma",
      secondary: true,
      cell: (r) => (
        <span className="text-muted">{r.last_reminded_at ? formatDateTime(r.last_reminded_at) : "Yuborilmagan"}</span>
      ),
    },
    {
      header: "Amallar",
      cell: (r) => (
        <div className="flex flex-wrap gap-1">
          <Button size="sm" variant="outline" onClick={() => void copy(r.suggested_message)}>
            <Copy aria-hidden /> Nusxa
          </Button>
          <Button size="sm" variant="outline" onClick={() => log.mutate(r)} disabled={log.isPending}>
            <Check aria-hidden /> Yubordim
          </Button>
        </div>
      ),
    },
  ];
  return (
    <Card>
      <div className="flex flex-wrap items-center gap-3 border-b border-border p-3">
        <p className="text-[13px] text-muted">
          Nasiya qarzdorlari. Tizim SMS yubormaydi: matnni nusxalab o‘zingiz yuboring, so‘ng “Yubordim” tugmasini bosing.
        </p>
      </div>
      <DataTable
        label="Eslatmalar"
        query={query}
        columns={columns}
        rowKey={(r) => r.customer.id}
        empty="Ro‘yxat bo‘sh"
        onPage={setPage}
      />
    </Card>
  );
}

export function NotificationsPage() {
  const can = useCan();
  const tabs = [{ value: "feed", label: "Xabarlar", content: <Feed /> }];
  if (can("customers.read")) tabs.push({ value: "reminders", label: "Qarz eslatmalari", content: <Reminders /> });
  return (
    <>
      <PageHeader title="Bildirishnomalar" hint="Ko‘rik muddati, kasallik, onasiz oila, qarz va kam qolgan mahsulot" />
      <Tabs items={tabs} label="Bildirishnomalar" />
    </>
  );
}
