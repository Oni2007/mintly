// Bar chart: this month's spending in each category (Recharts).
// Each bar takes its category's banknote colour, the same colour as the dot
// beside that category in the expense ledger.

import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { SpendingSummary } from "../api";
import { categoryColour } from "../categories";
import { formatINR } from "../format";

const SHORT_LABEL: Record<string, string> = { "Phone/Internet": "Phone" };

export default function SpendingChart({ summary }: { summary: SpendingSummary }) {
  // Recharts wants plain numbers, so convert paise to rupees just for drawing.
  const data = summary.by_category.map((row) => ({
    category: row.category,
    label: SHORT_LABEL[row.category] ?? row.category,
    rupees: row.total_paise / 100,
  }));

  return (
    <div className="chart" role="img" aria-label="Bar chart of spending by category this month">
      <ResponsiveContainer width="100%" height={250}>
        <BarChart data={data} margin={{ top: 8, right: 4, left: 0, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke="#dde6e2" />
          <XAxis dataKey="label" tickLine={false} axisLine={{ stroke: "#14342b" }} tick={{ fontSize: 13, fill: "#4c635b" }} interval={0} />
          <YAxis
            tickLine={false}
            axisLine={false}
            width={54}
            tick={{ fontSize: 13, fill: "#4c635b" }}
            tickFormatter={(value: number) => `₹${value.toLocaleString("en-IN")}`}
          />
          <Tooltip
            cursor={{ fill: "#f4f8f6" }}
            labelFormatter={(_, payload) => payload?.[0]?.payload?.category ?? ""}
            formatter={(value: number) => [formatINR(Math.round(value * 100)), "Spent"]}
          />
          <Bar dataKey="rupees" radius={[4, 4, 0, 0]} maxBarSize={46} isAnimationActive={false}>
            {data.map((row) => (
              <Cell key={row.category} fill={categoryColour(row.category)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
