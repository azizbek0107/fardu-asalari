import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { Toaster } from "sonner";
import { http, HttpResponse } from "msw";
import { useAuthStore } from "@/app/store/auth";
import { createQueryClient } from "@/lib/query";
import { server, url } from "@/test/server";

export const branch = { id: "b1", name: "Asosiy", address: "", phone: null, is_active: true };

/** Renders as a signed-in employee with the given permissions. */
export function renderApp(ui, { permissions = [], route = "/" } = {}) {
  useAuthStore.setState({ token: "t", status: "authenticated", pinOk: true });
  server.use(
    http.get(url("/auth/me"), () =>
      HttpResponse.json({
        id: "u1",
        username: "kassir",
        full_name: "Test Kassir",
        branch_id: null,
        must_change_password: false,
        has_pin: true,
        roles: [],
        permissions,
      }),
    ),
    http.get(url("/branches"), () => HttpResponse.json([branch])),
  );
  const client = createQueryClient();
  client.setDefaultOptions({ queries: { retry: false } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
      <Toaster />
    </QueryClientProvider>,
  );
}
