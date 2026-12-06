"use client";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import type { CategoryStat } from "@/lib/api-client";
import {
  CATEGORY_COLORS,
  formatCategory,
  formatTL,
} from "@/lib/utils";

export function CategoryPie({ data }: { data: CategoryStat[] }) {
  if (!data.length) {
    return (
      <p className="py-10 text-center text-sm text-ink-faint">
        No category data available yet.
      </p>
    );
  }

  const total = data.reduce((sum, item) => sum + item.total, 0);

  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row">
      <div className="h-52 w-52 shrink-0">
        <ResponsiveContainer>
          <PieChart>
            <Pie
              data={data}
              dataKey="total"
              nameKey="category"
              innerRadius={55}
              outerRadius={90}
              paddingAngle={2}
              stroke="none"
            >
              {data.map((item) => (
                <Cell
                  key={item.category}
                  fill={CATEGORY_COLORS[item.category] ?? CATEGORY_COLORS.Other}
                />
              ))}
            </Pie>
            <Tooltip formatter={(value: number) => formatTL(value)} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <ul className="w-full space-y-2 text-sm">
        {data.map((item) => (
          <li
            key={item.category}
            className="flex items-center justify-between gap-3"
          >
            <span className="flex items-center gap-2">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{
                  background:
                    CATEGORY_COLORS[item.category] ?? CATEGORY_COLORS.Other,
                }}
              />
              {formatCategory(item.category)}
            </span>

            <span className="font-semibold">
              {formatTL(item.total)}{" "}
              <span className="font-normal text-ink-faint">
                {Math.round((item.total / total) * 100)}%
              </span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
