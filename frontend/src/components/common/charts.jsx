import { useId, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/button";

/** Axis labels: 250000 -> "250 ming", 1500000 -> "1,5 mln". */
export function compactNumber(value) {
  const short = (n) => String(Math.round(n * 10) / 10).replace(".", ",");
  const abs = Math.abs(value);
  if (abs >= 1e9) return `${short(value / 1e9)} mlrd`;
  if (abs >= 1e6) return `${short(value / 1e6)} mln`;
  if (abs >= 1e3) return `${short(value / 1e3)} ming`;
  return short(value);
}

/**
 * One axis, hairline grid, hover tooltip, and a table view for screen readers and exact values.
 * Numbers are converted only for drawing; the table and tooltip show the original strings.
 */
export function Chart({
  title,
  data,
  x,
  formatX,
  formatY,
  formatValue = (v) => String(v),
  series,
  kind = "area",
  height = 240,
}) {
  const [table, setTable] = useState(false);
  const id = useId();
  const points = data.map((row) => {
    const point = { [x]: row[x] ?? "" };
    for (const s of series) point[s.key] = Number(row[s.key] ?? 0);
    return point;
  });
  const common = (
    <>
      <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
      <XAxis
        dataKey={x}
        tickFormatter={formatX}
        tick={{ fill: "var(--muted)", fontSize: 12 }}
        axisLine={{ stroke: "var(--chart-grid)" }}
        tickLine={false}
        minTickGap={24}
      />
      <YAxis
        tickFormatter={formatY}
        tick={{ fill: "var(--muted)", fontSize: 12 }}
        axisLine={false}
        tickLine={false}
        width={68}
        allowDecimals={false}
      />
      <Tooltip
        cursor={kind === "bar" ? { fill: "var(--surface-2)" } : { stroke: "var(--input)" }}
        formatter={(value, name) => [formatValue(Number(value)), name]}
        labelFormatter={(label) => formatX(String(label))}
        contentStyle={{
          background: "var(--surface)",
          border: "1px solid var(--border)",
          borderRadius: 8,
          color: "var(--foreground)",
        }}
        itemStyle={{ color: "var(--foreground)" }}
      />
      {series.length > 1 && (
        <Legend
          iconType="circle"
          iconSize={9}
          formatter={(value) => <span style={{ color: "var(--foreground)" }}>{value}</span>}
        />
      )}
    </>
  );
  return (
    <figure aria-label={title}>
      <div className="mb-1 flex justify-end">
        <Button variant="ghost" size="sm" onClick={() => setTable((t) => !t)} aria-pressed={table}>
          {table ? "Diagramma" : "Jadval"}
        </Button>
      </div>
      {table ? (
        <div className="max-h-72 overflow-y-auto">
          <table className="w-full text-left text-[13px]">
            <caption className="sr-only">{title}</caption>
            <thead className="sticky top-0 bg-surface text-muted">
              <tr>
                <th scope="col" className="py-1.5">
                  Davr
                </th>
                {series.map((s) => (
                  <th key={s.key} scope="col" className="py-1.5 text-right">
                    {s.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((row) => (
                <tr key={String(row[x])} className="border-t border-border">
                  <td className="py-1.5">{formatX(String(row[x]))}</td>
                  {series.map((s) => (
                    <td key={s.key} className="py-1.5 text-right tabular-nums">
                      {formatValue(row[s.key] ?? 0)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div style={{ height }}>
          <ResponsiveContainer width="100%" height="100%">
            {kind === "bar" ? (
              <BarChart data={points} barGap={2} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                {common}
                {series.map((s) => (
                  <Bar
                    key={s.key}
                    dataKey={s.key}
                    name={s.label}
                    fill={s.color}
                    maxBarSize={24}
                    radius={[4, 4, 0, 0]}
                  />
                ))}
              </BarChart>
            ) : kind === "line" ? (
              <LineChart data={points} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                {common}
                {series.map((s) => (
                  <Line
                    key={s.key}
                    dataKey={s.key}
                    name={s.label}
                    stroke={s.color}
                    strokeWidth={2}
                    dot={false}
                    activeDot={{ r: 4, stroke: "var(--surface)", strokeWidth: 2 }}
                  />
                ))}
              </LineChart>
            ) : (
              <AreaChart data={points} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                {common}
                {series.map((s) => (
                  <Area
                    key={s.key}
                    id={`${id}-${s.key}`}
                    dataKey={s.key}
                    name={s.label}
                    stroke={s.color}
                    strokeWidth={2}
                    fill={s.color}
                    fillOpacity={0.1}
                    activeDot={{ r: 4, stroke: "var(--surface)", strokeWidth: 2 }}
                  />
                ))}
              </AreaChart>
            )}
          </ResponsiveContainer>
        </div>
      )}
    </figure>
  );
}
