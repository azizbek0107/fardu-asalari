import { PageHeader } from "@/components/common/page";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { PasswordForm } from "@/features/auth/components/password-form";
import { PinChangeForm } from "@/features/auth/components/pin-change-form";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { useApi, useApiMutation } from "@/lib/query";

export function AccountPage() {
  const sessions = useApi("/auth/sessions");
  const revoke = useApiMutation({
    fn: (id) => api.delete(`/auth/sessions/${id}`),
    success: "Sessiya yakunlandi",
  });
  return (
    <>
      <PageHeader title="Hisob" />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Parolni o‘zgartirish" hint="Boshqa qurilmalardagi sessiyalar yakunlanadi" />
          <CardBody>
            <PasswordForm />
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="PIN kodni o‘zgartirish" hint="Ilovani ochishda so‘raladigan 4 xonali kod" />
          <CardBody>
            <PinChangeForm />
          </CardBody>
        </Card>
        <Card className="lg:col-span-2">
          <CardHeader title="Faol sessiyalar" />
          <ul>
            {sessions.data?.map((s) => (
              <li
                key={s.id}
                className="flex items-center justify-between gap-3 border-b border-border px-5 py-3 last:border-0"
              >
                <div className="min-w-0">
                  <p className="truncate" title={s.user_agent ?? ""}>
                    {s.ip} {s.is_current && <Badge tone="success">Shu qurilma</Badge>}
                  </p>
                  <p className="truncate text-[13px] text-muted">{s.user_agent}</p>
                  <p className="text-[13px] text-muted">Oxirgi faollik: {formatDateTime(s.last_used_at)}</p>
                </div>
                {!s.is_current && (
                  <Button variant="outline" size="sm" onClick={() => revoke.mutate(s.id)} disabled={revoke.isPending}>
                    Yakunlash
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </>
  );
}
