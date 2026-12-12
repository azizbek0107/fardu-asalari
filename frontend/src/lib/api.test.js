import { http as mock, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { useAuthStore } from "@/app/store/auth";
import { api, ApiError, login, toApiError } from "@/lib/api";
import { server, url } from "@/test/server";

const error = (status, code, message, details = null) =>
  HttpResponse.json({ error: { code, message, details } }, { status });

describe("access token refresh", () => {
  it("refreshes once for parallel requests and repeats them", async () => {
    useAuthStore.getState().setToken("old");
    let refreshes = 0;
    server.use(
      mock.post(url("/auth/refresh"), ({ request }) => {
        refreshes++;
        expect(request.headers.get("x-requested-with")).toBe("XMLHttpRequest");
        return HttpResponse.json({ access_token: "new", token_type: "bearer", expires_in: 900 });
      }),
      mock.get(url("/ping"), ({ request }) =>
        request.headers.get("authorization") === "Bearer new"
          ? HttpResponse.json({ ok: true })
          : error(401, "unauthorized", "x"),
      ),
    );
    const results = await Promise.all([api.get("/ping"), api.get("/ping"), api.get("/ping")]);
    expect(results).toEqual([{ ok: true }, { ok: true }, { ok: true }]);
    expect(refreshes).toBe(1);
    expect(useAuthStore.getState().token).toBe("new");
  });
  it("signs out when the refresh is refused", async () => {
    useAuthStore.getState().setToken("old");
    server.use(
      mock.post(url("/auth/refresh"), () => error(401, "invalid_refresh", "Sessiya yakunlangan")),
      mock.get(url("/ping"), () => error(401, "unauthorized", "x")),
    );
    await expect(api.get("/ping")).rejects.toMatchObject({ code: "invalid_refresh" });
    expect(useAuthStore.getState().status).toBe("anonymous");
  });
  it("keeps the session when only the network failed", async () => {
    useAuthStore.getState().setToken("old");
    server.use(
      mock.post(url("/auth/refresh"), () => HttpResponse.error()),
      mock.get(url("/ping"), () => error(401, "unauthorized", "x")),
    );
    await expect(api.get("/ping")).rejects.toMatchObject({ code: "network" });
    expect(useAuthStore.getState().status).toBe("authenticated");
  });
  it("does not loop when the new token is refused too", async () => {
    useAuthStore.getState().setToken("old");
    let calls = 0;
    server.use(
      mock.post(url("/auth/refresh"), () => HttpResponse.json({ access_token: "new" })),
      mock.get(url("/ping"), () => {
        calls++;
        return error(401, "unauthorized", "x");
      }),
    );
    await expect(api.get("/ping")).rejects.toBeInstanceOf(ApiError);
    expect(calls).toBe(2);
  });
});

describe("errors", () => {
  it("wrong password is not treated as an expired session", async () => {
    server.use(mock.post(url("/auth/login"), () => error(401, "invalid_credentials", "Login yoki parol noto'g'ri")));
    await expect(login("a", "b")).rejects.toMatchObject({ message: "Login yoki parol noto'g'ri" });
  });
  it("exposes field errors", async () => {
    server.use(mock.post(url("/x"), () => error(422, "validation_error", "m", [{ field: "phone", message: "xato" }])));
    const failure = toApiError(await api.post("/x", {}).catch((e) => e));
    expect(failure.fieldErrors).toEqual([{ field: "phone", message: "xato" }]);
  });
  it("sends the idempotency key", async () => {
    let key = null;
    server.use(
      mock.post(url("/x"), ({ request }) => {
        key = request.headers.get("idempotency-key");
        return HttpResponse.json({});
      }),
    );
    await api.post("/x", {}, "key-12345678");
    expect(key).toBe("key-12345678");
  });
  it("hides technical details", () => {
    expect(toApiError(new TypeError("x is undefined")).message).toBe("Kutilmagan xatolik");
  });
});

describe("pin lock", () => {
  it("does not refresh the token and keeps the server message when the PIN is locked", async () => {
    let refreshed = 0;
    server.use(
      mock.post(url("/auth/pin/verify"), () => error(401, "pin_locked", "PIN 5 marta xato kiritildi")),
      mock.post(url("/auth/refresh"), () => {
        refreshed++;
        return HttpResponse.json({ access_token: "x", expires_in: 900 });
      }),
    );
    useAuthStore.setState({ token: "t", status: "authenticated", pinOk: false });
    await expect(api.post("/auth/pin/verify", { pin: "1111" })).rejects.toMatchObject({
      code: "pin_locked",
      message: "PIN 5 marta xato kiritildi",
    });
    expect(refreshed).toBe(0);
    expect(useAuthStore.getState().status).toBe("anonymous");
  });
});
