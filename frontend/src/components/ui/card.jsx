import { cn } from "@/lib/utils";

export const Card = ({ className, ...props }) => (
  <section className={cn("min-w-0 rounded-lg border border-border bg-surface", className)} {...props} />
);

export function CardHeader({ title, hint, actions }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-5">
      <div>
        <h2 className="text-[15px] font-bold">{title}</h2>
        {hint && <p className="text-[13px] text-muted">{hint}</p>}
      </div>
      {actions}
    </div>
  );
}

export const CardBody = ({ className, ...props }) => <div className={cn("p-4 sm:p-5", className)} {...props} />;
