import { QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Toaster } from "sonner";
import { mayHaveSession, useAuthStore } from "@/app/store/auth";
import { useUiStore } from "@/app/store/ui";
import { refreshAccessToken } from "@/lib/api";
import { createQueryClient } from "@/lib/query";

function useSessionRestore() {
  useEffect(() => {
    if (useAuthStore.getState().status !== "loading") return;
    if (!mayHaveSession()) {
      useAuthStore.getState().clear();
      return;
    }
    refreshAccessToken().catch(() => useAuthStore.getState().clear());
  }, []);
}

export function Providers({ children }) {
  const [client] = useState(createQueryClient);
  const theme = useUiStore((s) => s.theme);
  const status = useAuthStore((s) => s.status);
  useSessionRestore();
  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);
  useEffect(() => {
    // The next user of this computer must not see cached data.
    if (status === "anonymous") client.clear();
  }, [status, client]);
  return (
    <QueryClientProvider client={client}>
      {children}
      <Toaster theme={theme} position="top-right" richColors closeButton />
    </QueryClientProvider>
  );
}
