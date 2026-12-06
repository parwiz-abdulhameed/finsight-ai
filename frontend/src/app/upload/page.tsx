"use client";
import { useCallback, useEffect, useRef, useState, type DragEvent } from "react";
import { UploadCloud } from "lucide-react";
import { ApiError, receiptsApi, type Receipt } from "@/lib/api-client";
import { AppShell } from "@/components/app-shell";
import { ReceiptCard } from "@/components/receipt-card";
import { DemoButtons } from "@/components/demo-buttons";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";

const MAX_MB = 10;
const ACCEPT = ["image/jpeg", "image/png", "image/webp", "application/pdf"];

interface Job {
  key: string;
  name: string;
  id?: string;
  receipt?: Receipt;
  error?: string;
}

export default function UploadPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [drag, setDrag] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  const patch = (key: string, p: Partial<Job>) =>
    setJobs((js) => js.map((j) => (j.key === key ? { ...j, ...p } : j)));

  const addIds = useCallback((id: string, name: string) => {
    setJobs((js) => [{ key: id, name, id }, ...js]);
  }, []);

  async function handleFiles(files: FileList | File[]) {
    for (const f of Array.from(files)) {
      const key = `${f.name}-${Date.now()}-${Math.random()}`;

      if (!ACCEPT.includes(f.type)) {
        setJobs((j) => [
          { key, name: f.name, error: "Only JPG, PNG, WEBP, or PDF files are supported." },
          ...j,
        ]);
        continue;
      }

      if (f.size > MAX_MB * 1024 * 1024) {
        setJobs((j) => [
          { key, name: f.name, error: `File exceeds the ${MAX_MB} MB size limit.` },
          ...j,
        ]);
        continue;
      }

      setJobs((j) => [{ key, name: f.name }, ...j]);

      try {
        const r = await receiptsApi.upload(f);
        patch(key, { id: r.id });
      } catch (e) {
        patch(key, {
          error: e instanceof ApiError ? e.message : "Upload failed.",
        });
      }
    }
  }

  // Poll receipt processing status every 2 seconds
  useEffect(() => {
    const pending = jobs.filter(
      (j) => j.id && (!j.receipt || j.receipt.status === "PROCESSING")
    );

    if (!pending.length) return;

    const t = setInterval(async () => {
      for (const j of pending) {
        try {
          const r = await receiptsApi.get(j.id!);
          patch(j.key, { receipt: r });
        } catch {
          // Retry on the next polling cycle
        }
      }
    }, 2000);

    return () => clearInterval(t);
  }, [jobs]);

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDrag(false);
    handleFiles(e.dataTransfer.files);
  };

  return (
    <AppShell>
      <h1 className="mb-6 text-2xl font-bold">Upload Receipt</h1>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={onDrop}
        onClick={() => input.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) =>
          (e.key === "Enter" || e.key === " ") && input.current?.click()
        }
        className={cn(
          "flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed bg-white px-6 py-12 text-center transition-colors",
          drag
            ? "border-brand bg-brand-tint"
            : "border-paper-line hover:border-brand"
        )}
      >
        <UploadCloud size={36} className="text-brand" />

        <p className="font-semibold">
          Drag and drop your receipts here or browse files
        </p>

        <p className="text-sm text-ink-soft">
          Store receipts, e-invoices, or bank statements · JPG, PNG, WEBP, PDF ·
          Maximum {MAX_MB} MB
        </p>

        <input
          ref={input}
          type="file"
          multiple
          accept={ACCEPT.join(",")}
          className="hidden"
          onChange={(e) => {
            if (e.target.files) handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
      </div>

      <Card className="mt-4">
        <p className="mb-3 text-sm font-semibold">
          Don't have a file? Try the application with sample receipts:
        </p>

        <DemoButtons
          onDone={(kind, id) => {
            if (kind === "ocr" && id) {
              addIds(id, "Sample Receipt (OCR Demo)");
            }
          }}
        />
      </Card>

      <div className="mt-6 space-y-3">
        {jobs.map((j) =>
          j.error ? (
            <div
              key={j.key}
              role="alert"
              className="rounded-xl bg-bad-tint p-4 text-sm text-bad"
            >
              <b>{j.name}</b> — {j.error}
            </div>
          ) : j.receipt ? (
            <ReceiptCard key={j.key} receipt={j.receipt} />
          ) : (
            <div
              key={j.key}
              className="rounded-xl border border-paper-line bg-white p-4 text-sm text-ink-soft"
            >
              {j.name} —{" "}
              {j.id
                ? "Queued, waiting for processing..."
                : "Uploading..."}
            </div>
          )
        )}
      </div>
    </AppShell>
  );
}
