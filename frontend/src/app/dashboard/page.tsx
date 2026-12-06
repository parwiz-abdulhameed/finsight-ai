"use client";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, TrendingDown, TrendingUp } from "lucide-react";
import { analyticsApi, receiptsApi, type CategoryStat, type MonthStat, type Notification, type Receipt, type Summary } from "@/lib/api-client";
import { AppShell } from "@/components/app-shell";
import { Card, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { CategoryPie } from "@/components/charts/category-pie";
import { MonthlyTrend } from "@/components/charts/monthly-trend";
import { ReceiptCard } from "@/components/receipt-card";
import { DemoButtons } from "@/components/demo-buttons";
import { formatCategory, formatDate, formatTL } from "@/lib/utils";

export default function DashboardPage() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [cats, setCats] = useState<CategoryStat[]>([]);
  const [months, setMonths] = useState<MonthStat[]>([]);
  const [notes, setNotes] = useState<Notification[]>([]);
  const [receipts, setReceipts] = useState<Receipt[]>([]);
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState(false);

  const load = useCallback(async () => {
    try {
      const [s, c, m, n, r] = await Promise.all([
        analyticsApi.summary(),
        analyticsApi.categories(),
        analyticsApi.monthly(6),
        analyticsApi.notifications(),
        receiptsApi.list(8),
      ]);
      setSummary(s);
      setCats(c);
      setMonths(m);
      setNotes(n);
      setReceipts(r);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load data");
    } finally {
      setLoaded(true);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Live tracking while receipts are being processed
  useEffect(() => {
    if (!summary?.processing_count) return;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [summary?.processing_count, load]);

  const diff =
    summary && summary.prev_month_total > 0
      ? ((summary.month_total - summary.prev_month_total) / summary.prev_month_total) * 100
      : null;

  const unread = notes.filter((n) => !n.is_read);
  const empty = loaded && summary && summary.receipt_count === 0 && summary.processing_count === 0;

  return (
    <AppShell>
      <h1 className="mb-6 text-2xl font-bold">Dashboard</h1>

      {error && (
        <p role="alert" className="mb-4 rounded-lg bg-bad-tint px-4 py-3 text-sm text-bad">
          {error}
        </p>
      )}

      {empty ? (
        <Card className="mx-auto max-w-xl text-center">
          <h2 className="text-lg font-semibold">No receipts yet</h2>
          <p className="mb-4 mt-1 text-sm text-ink-soft">
            Upload your own receipt or try the application immediately with sample data.
          </p>
          <div className="flex flex-col items-center gap-3">
            <DemoButtons onDone={load} />
            <Link href="/upload">
              <Button variant="ghost">Upload Receipt</Button>
            </Link>
          </div>
        </Card>
      ) : (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-5">
            <Card className="lg:col-span-3">
              <p className="text-sm text-ink-soft">Spending This Month</p>
              <p className="mt-1 text-4xl font-extrabold tracking-tight">
                {formatTL(summary?.month_total)}
              </p>

              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-ink-soft">
                {diff !== null && (
                  <span className={`flex items-center gap-1 font-semibold ${diff > 0 ? "text-bad" : "text-ok"}`}>
                    {diff > 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
                    {Math.abs(Math.round(diff))}% {diff > 0 ? "more" : "less"} than last month
                  </span>
                )}

                {summary?.top_category && (
                  <span>
                    Top category: <b className="text-ink">{formatCategory(summary.top_category)}</b>
                  </span>
                )}

                <span>{summary?.receipt_count ?? 0} receipts</span>

                {!!summary?.processing_count && (
                  <span className="font-semibold text-signal">
                    {summary.processing_count} receipts processing...
                  </span>
                )}
              </div>

              <div className="mt-5 border-t border-paper-line pt-4">
                <DemoButtons onDone={load} />
              </div>
            </Card>

            <Card className="lg:col-span-2">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-base font-semibold">
                  <AlertTriangle size={18} className="text-signal" />
                  Notifications
                  {unread.length > 0 && (
                    <span className="rounded-full bg-signal px-2 text-xs text-white">
                      {unread.length}
                    </span>
                  )}
                </h2>

                {unread.length > 0 && (
                  <button
                    className="text-xs font-semibold text-brand"
                    onClick={async () => {
                      await analyticsApi.readAll();
                      load();
                    }}
                  >
                    Mark all as read
                  </button>
                )}
              </div>

              {notes.length === 0 ? (
                <p className="text-sm text-ink-faint">Everything looks good.</p>
              ) : (
                <ul className="max-h-48 space-y-3 overflow-y-auto">
                  {notes.slice(0, 6).map((n) => (
                    <li
                      key={n.id}
                      className={`rounded-lg p-3 text-sm ${n.is_read ? "bg-paper" : "bg-signal-tint"}`}
                    >
                      <div className="font-semibold">{n.title}</div>
                      <div className="text-ink-soft">{n.message}</div>
                      <div className="mt-1 text-xs text-ink-faint">
                        {formatDate(n.created_at)}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardTitle>Spending by Category</CardTitle>
              <CategoryPie data={cats} />
            </Card>

            <Card>
              <CardTitle>Monthly Spending</CardTitle>
              <MonthlyTrend data={months} />
            </Card>
          </div>

          <section>
            <h2 className="mb-3 text-base font-semibold">Recent Receipts</h2>
            <div className="grid gap-3 md:grid-cols-2">
              {receipts.map((r) => (
                <ReceiptCard key={r.id} receipt={r} />
              ))}
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}

