import { ChevronLeft, ChevronRight } from "lucide-react";
import { ScrollRegion } from "@/components/common/scroll-region";
import { EmptyState, ErrorState, LoadingRows } from "@/components/common/states";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function DataTable({ label, query, columns, rowKey, empty, emptyText, onPage }) {
  if (query.isPending) return <LoadingRows />;
  if (query.error && !query.data) return <ErrorState message={query.error.message} onRetry={() => query.refetch()} />;
  const data = query.data;
  const rows = Array.isArray(data) ? data : (data?.items ?? []);
  if (rows.length === 0) return <EmptyState title={empty} text={emptyText} />;
  return (
    <>
      <ScrollRegion label={`${label}: jadval`} className={cn("transition-opacity", query.isFetching && "opacity-70")}>
        <table className="w-full text-left" aria-label={label}>
          <thead>
            <tr className="border-b border-border text-[13px] text-muted">
              {columns.map((c) => (
                <th
                  key={c.header}
                  scope="col"
                  className={cn(
                    "px-4 py-2.5 font-semibold",
                    c.secondary && "hidden lg:table-cell",
                    c.numeric && "text-right",
                  )}
                >
                  {c.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={rowKey(row)} className="border-b border-border last:border-0 hover:bg-surface-2/50">
                {columns.map((c) => (
                  <td
                    key={c.header}
                    className={cn(
                      "px-4 py-3 align-middle",
                      c.secondary && "hidden lg:table-cell",
                      c.numeric && "text-right tabular-nums",
                      c.className,
                    )}
                  >
                    {c.cell(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </ScrollRegion>
      {data && !Array.isArray(data) && onPage && <Pagination page={data} onPage={onPage} />}
    </>
  );
}

function Pagination({ page, onPage }) {
  const pages = Math.max(1, Math.ceil(page.total / page.page_size));
  const from = (page.page - 1) * page.page_size + 1;
  const to = Math.min(page.total, page.page * page.page_size);
  return (
    <nav className="flex items-center justify-between gap-2 border-t border-border px-4 py-3" aria-label="Sahifalar">
      <p className="text-[13px] text-muted tabular-nums">
        {from}–{to} / {page.total}
      </p>
      <div className="flex gap-1">
        <Button
          variant="outline"
          size="icon"
          aria-label="Oldingi sahifa"
          disabled={page.page <= 1}
          onClick={() => onPage(page.page - 1)}
        >
          <ChevronLeft />
        </Button>
        <Button
          variant="outline"
          size="icon"
          aria-label="Keyingi sahifa"
          disabled={page.page >= pages}
          onClick={() => onPage(page.page + 1)}
        >
          <ChevronRight />
        </Button>
      </div>
    </nav>
  );
}
