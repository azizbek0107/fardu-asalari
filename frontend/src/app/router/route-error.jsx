import { useRouteError } from "react-router";
import { ErrorState } from "@/components/common/states";

/** Catches render errors and failed page downloads (e.g. after a new release was deployed). */
export function RouteError() {
  const error = useRouteError();
  const stale = error instanceof Error && /dynamically imported module|Importing a module/i.test(error.message);
  return (
    <ErrorState
      message={stale ? "Dastur yangilandi. Sahifani qayta yuklang" : "Sahifani ko‘rsatishda xatolik"}
      onRetry={() => window.location.reload()}
    />
  );
}
