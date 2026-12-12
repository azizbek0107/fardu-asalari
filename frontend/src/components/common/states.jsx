import { CircleAlert, Inbox } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const Skeleton = ({ className }) => (
  <div className={cn("animate-pulse rounded-md bg-surface-2", className)} aria-hidden />
);

export function LoadingRows({ rows = 5 }) {
  return (
    <div className="space-y-2 p-4" role="status" aria-label="Yuklanmoqda">
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className="h-11" />
      ))}
    </div>
  );
}

export function EmptyState({ title, text, action }) {
  return (
    <div className="flex flex-col items-center gap-2 px-4 py-12 text-center">
      <Inbox className="size-8 text-muted" aria-hidden />
      <p className="font-bold">{title}</p>
      {text && <p className="max-w-sm text-muted">{text}</p>}
      {action}
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="flex flex-col items-center gap-3 px-4 py-12 text-center" role="alert">
      <CircleAlert className="size-8 text-danger" aria-hidden />
      <p className="font-bold">{message}</p>
      {onRetry && (
        <Button variant="outline" size="sm" onClick={onRetry}>
          Qayta urinish
        </Button>
      )}
    </div>
  );
}
