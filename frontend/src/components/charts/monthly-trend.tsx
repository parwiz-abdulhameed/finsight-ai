"use client";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { MonthStat } from "@/lib/api-client";
import { formatTL } from "@/lib/utils";

const getMonthLabel = (month: string) => {
  const [year, monthNumber] = month.split("-").map(Number);
  return new Date(year, monthNumber - 1, 1).toLocaleDateString("en-US", {
    month: "short",
  });
};

export function MonthlyTrend({ data }: { data: MonthStat[] }) {
  const rows = data.map((d) => ({
    ...d,
    name: getMonthLabel(d.month),
  }));

  return (
    <div className="h-64">
      <ResponsiveContainer>
        <BarChart data={rows} margin={{ left: -10, right: 8, top: 8 }}>
          <CartesianGrid vertical={false} stroke="#DDE3E8" />
          <XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} />
          <YAxis
            tickLine={false}
            axisLine={false}
            fontSize={12}
            tickFormatter={(v) =>
              v >= 1000 ? `${Math.round(v / 1000)}K` : String(v)
            }
          />
          <Tooltip
            formatter={(v: number) => formatTL(v)}
            labelFormatter={(label) => `Spending in ${label}`}
            cursor={{ fill: "#F1F4F6" }}
          />
          <Bar dataKey="total" fill="#0B6E7F" radius={[5, 5, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
