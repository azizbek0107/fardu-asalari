import { useApi } from "@/lib/query";
import { useAuthStore } from "@/app/store/auth";
import { useUiStore } from "@/app/store/ui";

export function useMe() {
  const authenticated = useAuthStore((s) => s.status === "authenticated");
  return useApi("/auth/me", {}, { enabled: authenticated, staleTime: 60_000 });
}

/** UX only: hides what the server would refuse anyway. */
export function useCan() {
  const { data } = useMe();
  return (permission) => data?.permissions.includes(permission) ?? false;
}

export function useBranches() {
  return useApi("/branches", { active_only: true }, { staleTime: 300_000 });
}

/** Branch used for filters and new records: the employee's own one, else the header choice. */
export function useBranchId() {
  const chosen = useUiStore((s) => s.branchId);
  const { data: me } = useMe();
  const { data: branches } = useBranches();
  if (me?.branch_id) return me.branch_id;
  // Ignore a stored choice that no longer exists.
  return branches?.some((b) => b.id === chosen) ? chosen : undefined;
}
