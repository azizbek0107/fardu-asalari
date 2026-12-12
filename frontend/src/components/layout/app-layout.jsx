import { Bell, KeyRound, LogOut, Menu as MenuIcon, Moon, PanelLeftClose, Sun, X } from "lucide-react";
import { Dialog as RadixDialog } from "radix-ui";
import { useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { NAVIGATION } from "@/app/router/navigation";
import { useUiStore } from "@/app/store/ui";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/inputs";
import { Menu, MenuItem, MenuSeparator } from "@/components/ui/menu";
import { useBranches, useBranchId, useCan, useMe } from "@/features/auth/hooks";
import { logout } from "@/lib/api";
import { initials } from "@/lib/format";
import { useApi } from "@/lib/query";
import { cn } from "@/lib/utils";

function Brand() {
  return (
    <Link to="/" className="flex items-center gap-3 px-2 text-white">
      <img src="/favicon.svg" alt="" className="size-9 rounded-md ring-1 ring-white/15" />
      <span className="font-display text-2xl leading-none font-bold">AsalAri Pro</span>
    </Link>
  );
}

function Navigation({ onNavigate }) {
  const { data: me } = useMe();
  return (
    <nav aria-label="Asosiy menyu" className="space-y-6">
      {NAVIGATION.map((group) => {
        const items = group.items.filter((i) => i.permissions.some((p) => me?.permissions.includes(p)));
        if (items.length === 0) return null;
        return (
          <div key={group.title}>
            <p className="mb-1.5 px-3 text-xs text-white/50">{group.title}</p>
            <ul className="space-y-0.5">
              {items.map(({ path, label, icon: Icon }) => (
                <li key={path}>
                  <NavLink
                    to={path}
                    end={path === "/"}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      cn(
                        "flex items-center gap-3 rounded-full px-4 py-2.5 font-medium text-white/70 hover:bg-white/8 hover:text-white focus-visible:outline-accent",
                        isActive && "bg-accent font-bold text-accent-foreground shadow-[0_6px_20px_-6px_rgb(224_138_20/0.7)] hover:bg-accent hover:text-accent-foreground",
                      )
                    }
                  >
                    <Icon className="size-[18px]" aria-hidden />
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        );
      })}
    </nav>
  );
}

function MobileNavigation() {
  const { sidebarOpen, setSidebarOpen } = useUiStore();
  return (
    <RadixDialog.Root open={sidebarOpen} onOpenChange={setSidebarOpen}>
      <RadixDialog.Portal>
        <RadixDialog.Overlay className="fixed inset-0 z-40 bg-black/60 lg:hidden" />
        <RadixDialog.Content
          aria-describedby={undefined}
          className="fixed inset-y-0 left-0 z-50 w-72 space-y-6 overflow-y-auto bg-ink p-4 lg:hidden"
        >
          <div className="flex items-center justify-between">
            <RadixDialog.Title asChild>
              <div>
                <Brand />
              </div>
            </RadixDialog.Title>
            <RadixDialog.Close className="rounded-md p-2 text-white hover:bg-white/10" aria-label="Menyuni yopish">
              <X className="size-5" />
            </RadixDialog.Close>
          </div>
          <Navigation onNavigate={() => setSidebarOpen(false)} />
        </RadixDialog.Content>
      </RadixDialog.Portal>
    </RadixDialog.Root>
  );
}

function BranchPicker() {
  const { data: me } = useMe();
  const { data: branches } = useBranches();
  const setBranchId = useUiStore((s) => s.setBranchId);
  const current = useBranchId();
  if (!branches || branches.length < 2) return null;
  if (me?.branch_id) {
    return <span className="text-sm font-semibold">{branches.find((b) => b.id === me.branch_id)?.name}</span>;
  }
  return (
    <Select
      aria-label="Paseka"
      className="h-9 w-auto max-w-44"
      value={current ?? ""}
      onChange={(e) => setBranchId(e.target.value)}
    >
      <option value="">Barcha pasekalar</option>
      {branches.map((b) => (
        <option key={b.id} value={b.id}>
          {b.name}
        </option>
      ))}
    </Select>
  );
}

function NotificationBell() {
  const { data } = useApi("/notifications/unread-count", {}, { refetchInterval: 60_000 });
  const unread = data?.unread ?? 0;
  return (
    <Button asChild variant="ghost" size="icon" className="relative">
      <Link to="/notifications" aria-label={`Bildirishnomalar, o‘qilmagan: ${unread}`}>
        <Bell />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 grid min-w-5 place-items-center rounded-full bg-danger px-1 text-[11px] font-bold text-white">
            {unread > 99 ? "99+" : unread}
          </span>
        )}
      </Link>
    </Button>
  );
}

function UserMenu() {
  const { data: me } = useMe();
  const navigate = useNavigate();
  if (!me) return null;
  return (
    <Menu
      trigger={
        <button
          type="button"
          className="grid size-9 place-items-center rounded-full bg-ink text-xs font-bold text-accent ring-1 ring-border"
        >
          <span aria-hidden>{initials(me.full_name)}</span>
          <span className="sr-only">Hisob: {me.full_name}</span>
        </button>
      }
    >
      <div className="px-3 py-2">
        <p className="font-bold">{me.full_name}</p>
        <p className="text-[13px] text-muted">{me.username}</p>
      </div>
      <MenuSeparator />
      <MenuItem onSelect={() => void navigate("/account")}>
        <KeyRound /> Hisob va parol
      </MenuItem>
      <MenuItem onSelect={() => void logout().catch(() => undefined)} danger>
        <LogOut /> Chiqish
      </MenuItem>
    </Menu>
  );
}

// The photo behind each section (files in public/photos); other pages show the apiary.
const SECTION_PHOTOS = {
  "": "dashboard.jpg",
  hives: "hives.jpg",
  inspections: "inspections.jpg",
  treatments: "treatments.jpg",
  harvests: "harvests.jpg",
  products: "products.jpg",
  sales: "products.jpg",
  customers: "products.jpg",
  employees: "employees.jpg",
  inventory: "harvests.jpg",
  branches: "branches.jpg",
};

function PageBackground() {
  const { pathname } = useLocation();
  const photo = SECTION_PHOTOS[pathname.split("/")[1]] ?? "dashboard.jpg";
  // Pre-blurred copy (scripts/blur_photos.py); the original is the fallback, blurred by CSS.
  const [failed, setFailed] = useState({});
  const level = failed[photo] ?? 0;
  const src = level === 0 ? `/photos/bg/${photo}` : `/photos/${photo}`;
  return (
    <div className="app-bg" aria-hidden>
      {level < 2 && (
        <img
          key={src}
          src={src}
          alt=""
          className={level === 1 ? "app-bg-raw" : undefined}
          onError={() => setFailed((f) => ({ ...f, [photo]: level + 1 }))}
        />
      )}
    </div>
  );
}

const isDesktop = () => typeof matchMedia === "function" && matchMedia("(min-width: 1024px)").matches;

export function AppLayout() {
  const { theme, toggleTheme, setSidebarOpen, sidebarCollapsed, setSidebarCollapsed } = useUiStore();
  const can = useCan();
  // On a phone the burger opens the drawer; on a desktop it brings the folded section menu back.
  const openMenu = () => (isDesktop() ? setSidebarCollapsed(false) : setSidebarOpen(true));
  return (
    <div
      className={cn(
        "min-h-dvh transition-[padding] duration-300 ease-out motion-reduce:transition-none",
        !sidebarCollapsed && "lg:pl-64",
      )}
    >
      <PageBackground />
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-accent focus:px-4 focus:py-2 focus:text-accent-foreground"
      >
        Asosiy qismga o‘tish
      </a>
      <aside
        aria-label="Bo‘limlar"
        inert={sidebarCollapsed || undefined}
        className={cn(
          "glass-side fixed inset-y-0 left-0 z-40 hidden w-64 space-y-7 overflow-y-auto px-3 py-5 transition-transform duration-300 ease-out motion-reduce:transition-none lg:block",
          sidebarCollapsed && "-translate-x-full",
        )}
      >
        <div className="space-y-3">
          <Button
            variant="ghost"
            size="icon"
            className="text-white/70 hover:bg-white/10 hover:text-white"
            aria-label="Menyuni yopish"
            title="Menyuni yopish"
            onClick={() => setSidebarCollapsed(true)}
          >
            <PanelLeftClose />
          </Button>
          <Brand />
        </div>
        <Navigation />
      </aside>
      <MobileNavigation />
      <header className="glass-bar sticky top-0 z-30 flex h-14 items-center gap-2 border-b border-border px-4 sm:px-6">
        <Button
          variant="ghost"
          size="icon"
          className={cn(!sidebarCollapsed && "lg:hidden")}
          aria-label="Menyuni ochish"
          title="Menyuni ochish"
          onClick={openMenu}
        >
          <MenuIcon />
        </Button>
        <div className="flex-1" />
        <BranchPicker />
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          aria-label={theme === "dark" ? "Yorug‘ rejim" : "Tungi rejim"}
        >
          {theme === "dark" ? <Sun /> : <Moon />}
        </Button>
        {can("notifications.read") && <NotificationBell />}
        <UserMenu />
      </header>
      <main id="main" className="glass mx-auto max-w-[1400px] px-4 py-6 sm:px-6">
        <Outlet />
      </main>
    </div>
  );
}
