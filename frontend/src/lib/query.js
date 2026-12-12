import { QueryClient, useMutation, useQuery, useQueryClient, keepPreviousData } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, toApiError } from "@/lib/api";

export const createQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 15_000,
        retry: (count, error) => {
          const status = toApiError(error).status;
          return count < 2 && (status === 0 || status >= 500);
        },
      },
    },
  });

/** GET with caching. The key is [path, params], so invalidation by path prefix stays simple. */
export function useApi(path, params = {}, options = {}) {
  return useQuery({
    queryKey: [path, params],
    queryFn: ({ signal }) => api.get(path, params, signal),
    placeholderData: keepPreviousData,
    ...options,
  });
}

/** Writes change several screens at once (balance, debt, dashboard), so every active query is refreshed. */
export function useApiMutation(options) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: options.fn,
    onSuccess: (result, variables) => {
      void client.invalidateQueries();
      const message = typeof options.success === "function" ? options.success(result) : options.success;
      if (message) toast.success(message);
      options.onSuccess?.(result, variables);
    },
    onError: (error) => {
      if (!options.silent) toast.error(error.message);
      options.onError?.(error);
    },
  });
}
