import {
  cn,
  CATEGORY_COLORS,
  formatCategory,
} from "@/lib/utils";

export function CategoryBadge({
  category,
}: {
  category: string | null;
}) {
  const value = category || "Other";
  const color = CATEGORY_COLORS[value] ?? CATEGORY_COLORS.Other;

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-paper px-2.5 py-1 text-xs font-medium text-ink-soft">
      <span
        className="h-2 w-2 rounded-full"
        style={{ background: color }}
      />
      {formatCategory(value)}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const statusMap: Record<string, [string, string]> = {
    PROCESSING: ["Processing", "bg-signal-tint text-signal"],
    COMPLETED: ["Completed", "bg-ok-tint text-ok"],
    FAILED: ["Failed", "bg-bad-tint text-bad"],
  };

  const [label, className] = statusMap[status] ?? [
    status,
    "bg-paper text-ink-soft",
  ];

  return (
    <span
      className={cn(
        "rounded-full px-2.5 py-1 text-xs font-semibold",
        className
      )}
    >
      {label}
    </span>
  );
}
