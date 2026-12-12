import { useApi } from "@/lib/query";

export const usePaymentMethods = () => useApi("/payment-methods", { active_only: true }, { staleTime: 300_000 });
