import { Tabs as RadixTabs } from "radix-ui";

export function Tabs({ items, label }) {
  return (
    <RadixTabs.Root defaultValue={items[0]?.value}>
      <RadixTabs.List aria-label={label} className="mb-4 flex gap-1 overflow-x-auto border-b border-border">
        {items.map((t) => (
          <RadixTabs.Trigger
            key={t.value}
            value={t.value}
            className="-mb-px border-b-2 border-transparent px-3 py-2.5 font-semibold whitespace-nowrap text-muted hover:text-foreground data-[state=active]:border-foreground data-[state=active]:text-foreground"
          >
            {t.label}
          </RadixTabs.Trigger>
        ))}
      </RadixTabs.List>
      {items.map((t) => (
        <RadixTabs.Content key={t.value} value={t.value}>
          {t.content}
        </RadixTabs.Content>
      ))}
    </RadixTabs.Root>
  );
}
