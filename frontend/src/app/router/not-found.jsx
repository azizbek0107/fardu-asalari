import { Link } from "react-router";
import { EmptyState } from "@/components/common/states";
import { Button } from "@/components/ui/button";

export const NotFound = () => (
  <EmptyState
    title="Sahifa topilmadi"
    action={
      <Button asChild variant="outline">
        <Link to="/">Bosh sahifa</Link>
      </Button>
    }
  />
);
