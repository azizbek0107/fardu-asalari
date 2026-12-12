import { PageHeader } from "@/components/common/page";
import { Card } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { useCan } from "@/features/auth/hooks";
import { AuditTable } from "@/features/settings/components/audit-table";
import { FarmSettingsForm } from "@/features/settings/components/farm-settings-form";
import { PaymentMethods } from "@/features/settings/components/payment-methods";
import { RolesPanel } from "@/features/settings/components/roles-panel";
import { UsersPanel } from "@/features/settings/components/users-panel";

export function SettingsPage() {
  const can = useCan();
  const tabs = [];
  if (can("settings.manage")) {
    tabs.push({ value: "farm", label: "Umumiy", content: <FarmSettingsForm /> });
    tabs.push({ value: "methods", label: "To‘lov usullari", content: <PaymentMethods /> });
  }
  if (can("users.manage")) {
    tabs.push({ value: "users", label: "Foydalanuvchilar", content: <UsersPanel /> });
    tabs.push({ value: "roles", label: "Rollar", content: <RolesPanel /> });
  }
  if (can("audit.read")) {
    tabs.push({
      value: "audit",
      label: "Audit",
      content: (
        <Card>
          <AuditTable />
        </Card>
      ),
    });
  }
  return (
    <>
      <PageHeader title="Sozlamalar" />
      <Tabs items={tabs} label="Sozlamalar" />
    </>
  );
}
