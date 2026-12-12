import { useCallback } from "react";
import { useSearchParams } from "react-router";

/** List filters live in the URL: they survive reload, back button and sharing a link. */
export function useFilters(keys) {
  const [params, setParams] = useSearchParams();
  const values = Object.fromEntries(keys.map((k) => [k, params.get(k) ?? ""]));
  const page = Math.max(1, Number(params.get("page")) || 1);
  const update = useCallback(
    (changes, resetPage) =>
      setParams(
        (previous) => {
          const next = new URLSearchParams(previous);
          for (const [key, value] of Object.entries(changes)) {
            if (value) next.set(key, value);
            else next.delete(key);
          }
          if (resetPage) next.delete("page");
          return next;
        },
        { replace: true },
      ),
    [setParams],
  );
  const set = useCallback((key, value) => update({ [key]: value }, true), [update]);
  /** Several filters at once: consecutive `set` calls in one event would overwrite each other. */
  const setMany = useCallback((changes) => update(changes, true), [update]);
  const setPage = useCallback((value) => update({ page: String(value) }, false), [update]);
  return { values, page, set, setMany, setPage };
}
