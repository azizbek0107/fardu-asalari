import { useCallback, useRef } from "react";
import { newIdempotencyKey } from "@/lib/api";

/**
 * One key per opened form. A retry after a lost response reuses it, so the server answers with the
 * operation that already happened instead of repeating it. `renew` is called after success.
 */
export function useIdempotencyKey() {
  const ref = useRef(null);
  const get = useCallback(() => (ref.current ??= newIdempotencyKey()), []);
  const renew = useCallback(() => {
    ref.current = null;
  }, []);
  return { get, renew };
}
