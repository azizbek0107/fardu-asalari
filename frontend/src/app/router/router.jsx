import { createBrowserRouter } from "react-router";
import { RequireAuth, RequirePermission } from "@/app/router/guards";
import { NAV_ITEMS } from "@/app/router/navigation";
import { RouteError } from "@/app/router/route-error";
import { AppLayout } from "@/components/layout/app-layout";

function page(path, load, permissions) {
  const base = `/${path.split("/")[0] ?? ""}`;
  const required = permissions ?? NAV_ITEMS.find((n) => n.path === base)?.permissions ?? [];
  return {
    path,
    lazy: async () => {
      const { Component } = await load();
      return {
        Component: () => (
          <RequirePermission anyOf={required}>
            <Component />
          </RequirePermission>
        ),
      };
    },
  };
}

export const routes = [
  {
    path: "/login",
    lazy: async () => ({ Component: (await import("@/features/auth/pages/login-page")).LoginPage }),
    errorElement: <RouteError />,
  },
  {
    path: "/reset-password",
    lazy: async () => ({ Component: (await import("@/features/auth/pages/reset-password-page")).ResetPasswordPage }),
    errorElement: <RouteError />,
  },
  {
    path: "/",
    element: (
      <RequireAuth>
        <AppLayout />
      </RequireAuth>
    ),
    errorElement: <RouteError />,
    children: [
      {
        errorElement: <RouteError />,
        children: [
          page("", async () => ({ Component: (await import("@/features/dashboard/dashboard-page")).DashboardPage })),
          page("hives", async () => ({
            Component: (await import("@/features/hives/pages/hives-page")).HivesPage,
          })),
          page("hives/:hiveId", async () => ({
            Component: (await import("@/features/hives/pages/hive-profile-page")).HiveProfilePage,
          })),
          page("inspections", async () => ({
            Component: (await import("@/features/inspections/inspections-page")).InspectionsPage,
          })),
          page("harvests", async () => ({
            Component: (await import("@/features/harvests/harvests-page")).HarvestsPage,
          })),
          page("sales", async () => ({
            Component: (await import("@/features/sales/pages/sales-page")).SalesPage,
          })),
          page("customers", async () => ({
            Component: (await import("@/features/customers/pages/customers-page")).CustomersPage,
          })),
          page("customers/:customerId", async () => ({
            Component: (await import("@/features/customers/pages/customer-profile-page")).CustomerProfilePage,
          })),
          page("payments", async () => ({
            Component: (await import("@/features/payments/pages/payments-page")).PaymentsPage,
          })),
          page("notifications", async () => ({
            Component: (await import("@/features/notifications/notifications-page")).NotificationsPage,
          })),
          page("products", async () => ({
            Component: (await import("@/features/products/products-page")).ProductsPage,
          })),
          page("employees", async () => ({
            Component: (await import("@/features/employees/employees-page")).EmployeesPage,
          })),
          page("expenses", async () => ({
            Component: (await import("@/features/expenses/expenses-page")).ExpensesPage,
          })),
          page("inventory", async () => ({
            Component: (await import("@/features/inventory/inventory-page")).InventoryPage,
          })),
          page("reports", async () => ({
            Component: (await import("@/features/reports/reports-page")).ReportsPage,
          })),
          page("branches", async () => ({
            Component: (await import("@/features/branches/branches-page")).BranchesPage,
          })),
          page("settings", async () => ({
            Component: (await import("@/features/settings/settings-page")).SettingsPage,
          })),
          page(
            "account",
            async () => ({ Component: (await import("@/features/auth/pages/account-page")).AccountPage }),
            [],
          ),
          page("*", async () => ({ Component: (await import("@/app/router/not-found")).NotFound }), []),
        ],
      },
    ],
  },
];

export const router = createBrowserRouter(routes);
