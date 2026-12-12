import { act, renderHook } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { describe, expect, it } from "vitest";
import { useFilters } from "@/hooks/use-filters";
import { useIdempotencyKey } from "@/hooks/use-idempotency-key";

const wrapper = ({ children }) => <MemoryRouter initialEntries={["/x?search=ali&page=3"]}>{children}</MemoryRouter>;

describe("useFilters", () => {
  const setup = () =>
    renderHook(() => ({ filters: useFilters(["search", "status", "kind"]), location: useLocation() }), { wrapper });
  it("reads the URL", () => {
    const { result } = setup();
    expect(result.current.filters.values.search).toBe("ali");
    expect(result.current.filters.page).toBe(3);
  });
  it("changing a filter returns to the first page", () => {
    const { result } = setup();
    act(() => result.current.filters.set("status", "ACTIVE"));
    expect(result.current.location.search).toBe("?search=ali&status=ACTIVE");
  });
  it("clears empty values and keeps filters when paging", () => {
    const { result } = setup();
    act(() => result.current.filters.setPage(4));
    expect(result.current.location.search).toBe("?search=ali&page=4");
    act(() => result.current.filters.setMany({ search: "", status: "A", kind: "B" }));
    expect(result.current.location.search).toBe("?status=A&kind=B");
  });
});

describe("useIdempotencyKey", () => {
  it("is stable until renewed", () => {
    const { result, rerender } = renderHook(useIdempotencyKey);
    const first = result.current.get();
    rerender();
    expect(result.current.get()).toBe(first);
    result.current.renew();
    expect(result.current.get()).not.toBe(first);
  });
});
