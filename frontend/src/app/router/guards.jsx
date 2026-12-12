import { Navigate, useLocation } from "react-router";
import { useAuthStore } from "@/app/store/auth";
import { NAV_ITEMS } from "@/app/router/navigation";
import { EmptyState, ErrorState, LoadingRows } from "@/components/common/states";
import { useMe } from "@/features/auth/hooks";
import { ForcePasswordChange } from "@/features/auth/components/force-password-change";
import { PinLock, PinSetup } from "@/features/auth/components/pin-screens";

const FullPage = ({ children }) => <div className="mx-auto max-w-md pt-24">{children}</div>;

export function RequireAuth({ children }) {
  const status = useAuthStore((s) => s.status);
  const pinOk = useAuthStore((s) => s.pinOk);
  const me = useMe();
  const location = useLocation();
  if (status === "anonymous")
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (me.error && !me.data) {
    return (
      <FullPage>
        <ErrorState message={me.error.message} onRetry={() => void me.refetch()} />
      </FullPage>
    );
  }
  if (status === "loading" || !me.data) {
    return (
      <FullPage>
        <LoadingRows rows={3} />
      </FullPage>
    );
  }
  if (me.data.must_change_password) return <ForcePasswordChange />;
  // A 4-digit PIN guards the app: chosen once, then asked every time the app window is opened.
  if (!me.data.has_pin) return <PinSetup />;
  if (!pinOk) return <PinLock fullName={me.data.full_name} />;
  return children;
}

export function RequirePermission({ anyOf, children }) {
  const { data: me } = useMe();
  const location = useLocation();
  if (anyOf.length === 0 || anyOf.some((p) => me?.permissions.includes(p))) return children;
  // Staff without the dashboard start at the first section they may use.
  if (location.pathname === "/") {
    const first = NAV_ITEMS.find((n) => n.permissions.some((p) => me?.permissions.includes(p)));
    if (first) return <Navigate to={first.path} replace />;
  }
  return <EmptyState title="Ruxsat yo‘q" text="Bu bo‘lim uchun huquqingiz yo‘q. Administratorga murojaat qiling." />;
}
