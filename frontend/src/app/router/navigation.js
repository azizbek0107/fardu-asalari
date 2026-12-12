import {
  Banknote,
  Bell,
  Boxes,
  ChartColumn,
  ClipboardCheck,
  CreditCard,
  Droplet,
  Hexagon,
  LayoutDashboard,
  MapPinned,
  Settings,
  ShoppingBasket,
  Tag,
  Users,
  UserRoundCog,
} from "lucide-react";

export const NAVIGATION = [
  {
    title: "Paseka",
    items: [
      { path: "/", label: "Boshqaruv paneli", icon: LayoutDashboard, permissions: ["dashboard.read"] },
      { path: "/hives", label: "Ari oilalari", icon: Hexagon, permissions: ["hives.read"] },
      { path: "/inspections", label: "Ko‘rik va davolash", icon: ClipboardCheck, permissions: ["hives.read"] },
      { path: "/harvests", label: "Hosil", icon: Droplet, permissions: ["harvests.read"] },
      { path: "/notifications", label: "Bildirishnomalar", icon: Bell, permissions: ["notifications.read"] },
    ],
  },
  {
    title: "Savdo",
    items: [
      { path: "/sales", label: "Sotuvlar", icon: ShoppingBasket, permissions: ["sales.read"] },
      { path: "/customers", label: "Mijozlar", icon: Users, permissions: ["customers.read"] },
      { path: "/payments", label: "To‘lovlar", icon: CreditCard, permissions: ["payments.read"] },
      { path: "/products", label: "Mahsulot va narxlar", icon: Tag, permissions: ["sales.read", "harvests.read"] },
    ],
  },
  {
    title: "Boshqaruv",
    items: [
      { path: "/employees", label: "Xodimlar", icon: UserRoundCog, permissions: ["employees.manage"] },
      { path: "/expenses", label: "Xarajatlar", icon: Banknote, permissions: ["expenses.read"] },
      { path: "/inventory", label: "Ombor (jihoz, oziqa)", icon: Boxes, permissions: ["inventory.read"] },
      { path: "/reports", label: "Hisobotlar", icon: ChartColumn, permissions: ["reports.read"] },
      { path: "/branches", label: "Pasekalar", icon: MapPinned, permissions: ["branches.manage"] },
      {
        path: "/settings",
        label: "Sozlamalar",
        icon: Settings,
        permissions: ["settings.manage", "users.manage", "audit.read"],
      },
    ],
  },
];

export const NAV_ITEMS = NAVIGATION.flatMap((g) => g.items);
