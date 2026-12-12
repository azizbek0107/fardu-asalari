import { X } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/inputs";
import { cn } from "@/lib/utils";

/** Remote-search combobox following the ARIA listbox pattern. */
export function Combobox(props) {
  const { options, optionKey, optionLabel, selectedLabel, onSelect, onClear, onTerm, loading } = props;
  const [text, setText] = useState(props.term);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const listId = useId();
  useEffect(() => {
    const timer = setTimeout(() => onTerm(text.trim()), 250);
    return () => clearTimeout(timer);
  }, [text, onTerm]);
  if (selectedLabel) {
    return (
      <div className="flex h-10 items-center justify-between rounded-md border border-input/60 bg-surface-2 pl-3">
        <span className="truncate font-semibold">{selectedLabel}</span>
        <Button variant="ghost" size="icon" aria-label="Tanlovni bekor qilish" onClick={onClear}>
          <X />
        </Button>
      </div>
    );
  }
  const choose = (option) => {
    onSelect(option);
    setText("");
    setOpen(false);
  };
  const onKeyDown = (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      setOpen(true);
      const step = e.key === "ArrowDown" ? 1 : -1;
      setActive((a) => (options.length ? (a + step + options.length) % options.length : 0));
    } else if (e.key === "Enter" && open && options[active]) {
      e.preventDefault();
      choose(options[active]);
    } else if (e.key === "Escape" && open) {
      e.stopPropagation();
      setOpen(false);
    }
  };
  const expanded = open && text.trim().length >= 2;
  return (
    <div className="relative">
      <Input
        id={props.id}
        role="combobox"
        aria-expanded={expanded}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={expanded && options[active] ? `${listId}-${active}` : undefined}
        aria-invalid={props["aria-invalid"]}
        aria-describedby={props["aria-describedby"]}
        autoComplete="off"
        placeholder={props.placeholder}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setOpen(true);
          setActive(0);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={onKeyDown}
      />
      {expanded && (
        <ul
          id={listId}
          role="listbox"
          aria-label="Natijalar"
          className="absolute z-20 mt-1 max-h-64 w-full overflow-y-auto rounded-md border border-border bg-surface p-1 shadow-lg"
        >
          {options.length === 0 && (
            <li className="px-3 py-2 text-muted" role="presentation">
              {loading || text.trim() !== props.term ? "Qidirilmoqda…" : "Topilmadi"}
            </li>
          )}
          {options.map((option, i) => (
            // Keyboard selection is handled by the input (aria-activedescendant pattern).
            // eslint-disable-next-line jsx-a11y/click-events-have-key-events
            <li
              key={optionKey(option)}
              id={`${listId}-${i}`}
              role="option"
              tabIndex={-1}
              aria-selected={i === active}
              className={cn("cursor-pointer rounded-sm px-3 py-2", i === active && "bg-surface-2")}
              onMouseEnter={() => setActive(i)}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => choose(option)}
            >
              {optionLabel(option)}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
