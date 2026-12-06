"use client";
import { useState } from "react";
import { FlaskConical, ScanText } from "lucide-react";
import { receiptsApi } from "@/lib/api-client";
import { Button } from "@/components/ui/button";

export function DemoButtons({
  onDone,
}: {
  onDone: (kind: "seed" | "ocr", id?: string) => void;
}) {
  const [busy, setBusy] = useState<"seed" | "ocr" | null>(null);
  const [msg, setMsg] = useState("");

  async function run(kind: "seed" | "ocr") {
    setBusy(kind);
    setMsg("");

    try {
      if (kind === "seed") {
        const r = await receiptsApi.seedDemo();
        setMsg(
          `${r.created} sample receipts added successfully. Visit the Dashboard to explore your spending charts and notifications.`
        );
        onDone("seed");
      } else {
        const r = await receiptsApi.ocrSample();
        setMsg(
          "The sample receipt has been added to the OCR queue. The first run may take 1–2 minutes while the OCR model is downloaded."
        );
        onDone("ocr", r.id);
      }
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "The demo operation failed.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => run("seed")} disabled={!!busy}>
          <FlaskConical size={16} />
          {busy === "seed" ? "Loading..." : "Load Demo Data"}
        </Button>

        <Button
          variant="outline"
          onClick={() => run("ocr")}
          disabled={!!busy}
        >
          <ScanText size={16} />
          {busy === "ocr"
            ? "Submitting..."
            : "Process Sample Receipt with OCR"}
        </Button>
      </div>

      {msg && (
        <p role="status" className="mt-2 text-sm text-ink-soft">
          {msg}
        </p>
      )}
    </div>
  );
}
