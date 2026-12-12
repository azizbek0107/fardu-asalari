import { cn } from "@/lib/utils";

const base =
  "w-full rounded-md border border-input/60 bg-surface px-3 text-sm text-foreground placeholder:text-muted/70 disabled:cursor-not-allowed disabled:opacity-60 aria-invalid:border-danger";

export const Input = ({ className, ...props }) => <input className={cn(base, "h-10", className)} {...props} />;

export const Textarea = ({ className, ...props }) => (
  <textarea className={cn(base, "min-h-20 py-2", className)} {...props} />
);

/**
 * Native select: best keyboard, screen reader and mobile support. Its drop-down list is styled in
 * index.css (`.ui-select`, customizable select); older browsers show their own list.
 */
export const Select = ({ className, children, ...props }) => (
  <select className={cn(base, "ui-select h-10 pr-8", className)} {...props}>
    {children}
  </select>
);

export const Checkbox = ({ label, className, ...props }) => (
  <label className={cn("flex cursor-pointer items-center gap-2 text-sm", className)}>
    <input type="checkbox" className="size-4 accent-[var(--ring)]" {...props} />
    {label}
  </label>
);
