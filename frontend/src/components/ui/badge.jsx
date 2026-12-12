import { cn } from "@/lib/utils";

const tones = {
  neutral: "bg-surface-2 text-muted",
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
  danger: "bg-danger-soft text-danger",
  info: "bg-info-soft text-info",
};

export const Badge = ({ tone = "neutral", children }) => (
  <span
    className={cn(
      "inline-flex items-center rounded-sm px-2 py-0.5 text-xs font-semibold whitespace-nowrap",
      tones[tone],
    )}
  >
    {children}
  </span>
);
