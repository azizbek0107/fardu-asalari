import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { delay, http, HttpResponse } from "msw";
import { Route, Routes } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { RequirePermission } from "@/app/router/guards";
import { DataTable } from "@/components/tables/data-table";
import { LoginPage } from "@/features/auth/pages/login-page";
import { CustomerFormDialog } from "@/features/customers/components/customer-form-dialog";
import { PaymentDialog } from "@/features/payments/components/payment-dialog";
import { SaleDialog } from "@/features/sales/components/sale-dialog";
import { useAuthStore } from "@/app/store/auth";
import { useApi } from "@/lib/query";
import { renderApp } from "@/test/render";
import { server, url } from "@/test/server";

const customer = { id: "c1", full_name: "Ali Valiyev", phone: "+998901234567", code: "MJ-1001", kind: "RETAIL" };

const page = (items) => ({ items, total: items.length, page: 1, page_size: 20 });

describe("login", () => {
  beforeEach(() => useAuthStore.setState({ status: "anonymous" }));
  it("validates, shows the server message and clears the password", async () => {
    const user = userEvent.setup();
    server.use(
      http.post(url("/auth/login"), () =>
        HttpResponse.json(
          { error: { code: "invalid_credentials", message: "Login yoki parol noto'g'ri" } },
          { status: 401 },
        ),
      ),
    );
    renderApp(<LoginPage />);
    useAuthStore.setState({ status: "anonymous", token: null });
    await user.click(await screen.findByRole("button", { name: "Kirish" }));
    expect(await screen.findByText("Loginni kiriting")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Login"), "admin");
    await user.type(screen.getByLabelText("Parol"), "xato");
    await user.click(screen.getByRole("button", { name: "Kirish" }));
    expect(await screen.findByText("Login yoki parol noto'g'ri")).toBeInTheDocument();
    expect(screen.getByLabelText("Parol")).toHaveValue("");
  });
});

describe("customer form", () => {
  const open = () => renderApp(<CustomerFormDialog open onOpenChange={vi.fn()} />, { permissions: ["customers.manage"] });
  it("marks invalid fields for assistive technology", async () => {
    const user = userEvent.setup();
    open();
    await user.click(screen.getByRole("button", { name: "Saqlash" }));
    const phone = screen.getByLabelText(/^Telefon/);
    await waitFor(() => expect(phone).toHaveAttribute("aria-invalid", "true"));
    expect(phone).toHaveAccessibleDescription(/Telefon noto‘g‘ri/);
  });
  it("sends normalized data once, even when clicked repeatedly", async () => {
    const user = userEvent.setup();
    const bodies = [];
    server.use(
      http.post(url("/customers"), async ({ request }) => {
        bodies.push(await request.json());
        await delay(100);
        return HttpResponse.json({ ...customer }, { status: 201 });
      }),
    );
    open();
    await user.type(screen.getByLabelText(/^F\.I\.Sh/), "  Ali Valiyev ");
    await user.type(screen.getByLabelText(/^Telefon/), "90 123 45 67");
    const save = screen.getByRole("button", { name: "Saqlash" });
    await user.dblClick(save);
    await waitFor(() => expect(save).toBeDisabled());
    await user.click(save);
    await waitFor(() => expect(bodies).toHaveLength(1));
    expect(bodies[0]).toMatchObject({ full_name: "Ali Valiyev", phone: "+998901234567", kind: "RETAIL" });
  });
  it("puts a duplicate phone error on the phone field", async () => {
    const user = userEvent.setup();
    server.use(
      http.post(url("/customers"), () =>
        HttpResponse.json({ error: { code: "phone_taken", message: "Telefon band" } }, { status: 409 }),
      ),
    );
    open();
    await user.type(screen.getByLabelText(/^F\.I\.Sh/), "Ali Valiyev");
    await user.type(screen.getByLabelText(/^Telefon/), "901234567");
    await user.click(screen.getByRole("button", { name: "Saqlash" }));
    await waitFor(() => expect(screen.getByLabelText(/^Telefon/)).toHaveAccessibleDescription("Telefon band"));
  });
});

describe("payment form", () => {
  it("keeps the idempotency key when a lost request is retried", async () => {
    const user = userEvent.setup();
    const keys = [];
    server.use(
      http.get(url("/payment-methods"), () =>
        HttpResponse.json([{ id: "cash", code: "CASH", name: "Naqd", kind: "CASH", is_active: true }]),
      ),
      http.get(url("/sales"), () =>
        HttpResponse.json(page([{ id: "s1", sale_no: 7, sold_on: "2026-03-01", balance: "200000.00" }])),
      ),
      http.post(url("/payments"), ({ request }) => {
        keys.push(request.headers.get("idempotency-key"));
        return HttpResponse.error();
      }),
    );
    renderApp(<PaymentDialog open onOpenChange={vi.fn()} customer={customer} />, { permissions: ["payments.create"] });
    const sale = await screen.findByLabelText(/^Nasiya sotuv/);
    await within(sale).findByText(/№ 7/);
    await user.selectOptions(sale, "s1");
    expect(screen.getByLabelText(/^Summa/)).toHaveValue("200000");
    await user.selectOptions(screen.getByLabelText(/^To‘lov usuli/), "cash");
    const submit = screen.getByRole("button", { name: "Qabul qilish" });
    await user.click(submit);
    expect(await screen.findByText("Serverga ulanib bo‘lmadi")).toBeInTheDocument();
    await user.click(submit);
    await waitFor(() => expect(keys).toHaveLength(2));
    expect(keys[0]).toBeTruthy();
    expect(keys[0]).toBe(keys[1]);
  });
});

describe("sale dialog", () => {
  it("prices lines exactly, uses the wholesale price and sends a credit sale", async () => {
    const user = userEvent.setup();
    const bodies = [];
    server.use(
      http.get(url("/products"), () =>
        HttpResponse.json([
          { id: "p1", name: "Tog‘ asali", category: "HONEY", unit: "KG", price: "120000.00", wholesale_price: "100000.00", stock: "40.000" },
        ]),
      ),
      http.get(url("/payment-methods"), () =>
        HttpResponse.json([{ id: "cash", code: "CASH", name: "Naqd", kind: "CASH", is_active: true }]),
      ),
      http.post(url("/sales"), async ({ request }) => {
        bodies.push(await request.json());
        return HttpResponse.json({ id: "s1", sale_no: 1, paid_amount: "0.00" }, { status: 201 });
      }),
    );
    const shop = { ...customer, kind: "SHOP" };
    renderApp(<SaleDialog open onOpenChange={vi.fn()} customer={shop} />, { permissions: ["sales.create"] });
    const picker = await screen.findByLabelText("Mahsulot qo‘shish");
    await within(picker).findByText(/Tog‘ asali/);
    await user.selectOptions(picker, "p1");
    const qty = screen.getByLabelText("Tog‘ asali: miqdor");
    await user.clear(qty);
    await user.type(qty, "2,5");
    expect(screen.getByText(/^Jami:/)).toHaveTextContent("250 000");
    const paid = screen.getByLabelText("To‘lanadi (so‘m)");
    await user.clear(paid);
    await user.type(paid, "50000");
    await user.selectOptions(screen.getByLabelText("To‘lov usuli"), "cash");
    await user.click(screen.getByRole("button", { name: "Sotish" }));
    await waitFor(() => expect(bodies).toHaveLength(1));
    expect(bodies[0]).toMatchObject({
      customer_id: "c1",
      items: [{ product_id: "p1", quantity: "2.5", unit_price: null }],
      payment: { method_id: "cash", amount: "50000.00" },
    });
  });
});

describe("permissions", () => {
  const ui = (
    <Routes>
      <Route
        path="/reports"
        element={
          <RequirePermission anyOf={["reports.read"]}>
            <p>maxfiy</p>
          </RequirePermission>
        }
      />
      <Route
        path="/"
        element={
          <RequirePermission anyOf={["dashboard.read"]}>
            <p>panel</p>
          </RequirePermission>
        }
      />
      <Route path="/customers" element={<p>mijozlar</p>} />
    </Routes>
  );
  it("hides pages", async () => {
    renderApp(ui, { route: "/reports", permissions: ["customers.read"] });
    expect(await screen.findByText("Ruxsat yo‘q")).toBeInTheDocument();
    expect(screen.queryByText("maxfiy")).not.toBeInTheDocument();
  });
  it("shows allowed pages", async () => {
    renderApp(ui, { route: "/reports", permissions: ["reports.read"] });
    expect(await screen.findByText("maxfiy")).toBeInTheDocument();
  });
  it("sends staff without a dashboard to their first section", async () => {
    renderApp(ui, { permissions: ["customers.read"] });
    expect(await screen.findByText("mijozlar")).toBeInTheDocument();
  });
});

describe("data table", () => {
  const columns = [{ header: "Id", cell: (r) => r.id }];
  function Table({ onPage }) {
    const query = useApi("/rows");
    return (
      <DataTable label="Qatorlar" query={query} columns={columns} rowKey={(r) => r.id} empty="Bo‘sh" onPage={onPage} />
    );
  }
  it("loading, then empty", async () => {
    server.use(http.get(url("/rows"), () => HttpResponse.json(page([]))));
    renderApp(<Table />);
    expect(screen.getByRole("status", { name: "Yuklanmoqda" })).toBeInTheDocument();
    expect(await screen.findByText("Bo‘sh")).toBeInTheDocument();
  });
  it("error with a working retry", async () => {
    const user = userEvent.setup();
    let fail = true;
    server.use(
      http.get(url("/rows"), () =>
        fail
          ? HttpResponse.json({ error: { message: "Baza band" } }, { status: 503 })
          : HttpResponse.json(page([{ id: "r1" }])),
      ),
    );
    renderApp(<Table />);
    expect(await screen.findByText("Baza band")).toBeInTheDocument();
    fail = false;
    await user.click(screen.getByRole("button", { name: "Qayta urinish" }));
    expect(await screen.findByText("r1")).toBeInTheDocument();
  });
  it("pagination", async () => {
    const user = userEvent.setup();
    const onPage = vi.fn();
    server.use(
      http.get(url("/rows"), () => HttpResponse.json({ items: [{ id: "r1" }], total: 45, page: 2, page_size: 20 })),
    );
    renderApp(<Table onPage={onPage} />);
    expect(await screen.findByText("21–40 / 45")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Keyingi sahifa" }));
    expect(onPage).toHaveBeenCalledWith(3);
  });
});

describe("forgot password", () => {
  it("accepts a full link or just the code", async () => {
    const { extractResetToken } = await import("@/features/auth/components/forgot-password-dialog");
    const token = "a".repeat(30) + "_-B9";
    expect(extractResetToken(`http://127.0.0.1:5190/reset-password#${token}`)).toBe(token);
    expect(extractResetToken(`  ${token} `)).toBe(token);
    expect(extractResetToken("http://x/reset-password#")).toBeNull();
    expect(extractResetToken("short")).toBeNull();
    expect(extractResetToken("<script>alert(1)</script>".repeat(2))).toBeNull();
  });
});

describe("pin pad", () => {
  it("collects four digits from buttons or keyboard, then clears and shakes on a wrong PIN", async () => {
    const user = userEvent.setup();
    const { PinPad } = await import("@/features/auth/components/pin-pad");
    const tries = [];
    const onComplete = vi.fn(async (pin) => {
      tries.push(pin);
      if (pin !== "4826") throw new Error("wrong");
    });
    renderApp(<PinPad onComplete={onComplete} error="" busy={false} />);
    for (const k of ["1", "2", "3"]) await user.click(screen.getByRole("button", { name: k }));
    expect(screen.getByRole("img")).toHaveAccessibleName("3 ta raqam kiritildi, 4 tadan");
    await user.click(screen.getByRole("button", { name: "Oxirgi raqamni o‘chirish" }));
    await user.keyboard("39");
    await waitFor(() => expect(tries).toEqual(["1239"]));
    await waitFor(() => expect(screen.getByRole("img")).toHaveAccessibleName("0 ta raqam kiritildi, 4 tadan"));
    await user.keyboard("4826");
    await waitFor(() => expect(tries).toEqual(["1239", "4826"]));
  });
});
