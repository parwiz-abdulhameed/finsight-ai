"use client";
import { useState } from "react";
import { ChevronDown, Loader2 } from "lucide-react";
import type { Receipt } from "@/lib/api-client";
import { formatDate, formatTL } from "@/lib/utils";
import { CategoryBadge, StatusBadge } from "@/components/ui/badge";

export function ReceiptCard({ receipt: r }: { receipt: Receipt }) {
  const [open, setOpen] = useState(false);
  const processing = r.status === "PROCESSING";

  return (
    <div className="rounded-xl border border-paper-line bg-white">
      <button
        onClick={() => r.items.length && setOpen(!open)}
        className="flex w-full items-center justify-between gap-3 p-4 text-left"
        aria-expanded={open}
      >
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="truncate font-semibold">
              {processing
                ? r.original_filename ?? "Receipt"
                : r.merchant_name ?? "Unknown Merchant"}
            </span>

            {r.is_demo && (
              <span className="rounded bg-brand-tint px-1.5 py-0.5 text-[11px] font-semibold text-brand">
                Demo
              </span>
            )}
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-ink-soft">
            {r.status === "COMPLETED" ? (
              <>
                <span>{formatDate(r.receipt_date)}</span>
                <CategoryBadge category={r.category} />
              </>
            ) : (
              <StatusBadge status={r.status} />
            )}

            {processing && (
              <Loader2 size={14} className="animate-spin text-signal" />
            )}
          </div>

          {r.status === "FAILED" && (
            <p className="mt-1 text-xs text-bad">
              {r.error_message || "Receipt processing failed."}
            </p>
          )}
        </div>

        <div className="flex items-center gap-2">
          {r.status === "COMPLETED" && (
            <span className="font-bold">{formatTL(r.total_amount)}</span>
          )}

          {r.items.length > 0 && (
            <ChevronDown
              size={16}
              className={open ? "rotate-180" : ""}
            />
          )}
        </div>
      </button>

      {open && (
        <ul className="space-y-1 border-t border-paper-line px-4 py-3 text-sm">
          {r.items.map((item, index) => (
            <li key={index} className="flex justify-between gap-3">
              <span className="text-ink-soft">{item.name}</span>
              <span>{formatTL(item.price)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
