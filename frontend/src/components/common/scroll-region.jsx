import { cn } from "@/lib/utils";

/** Wide content that scrolls sideways; focusable so that the keyboard can scroll it too. */
export const ScrollRegion = ({ label, className, children }) => (
  // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
  <div role="region" aria-label={label} tabIndex={0} className={cn("overflow-x-auto", className)}>
    {children}
  </div>
);
