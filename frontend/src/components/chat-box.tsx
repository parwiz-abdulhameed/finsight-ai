"use client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Send } from "lucide-react";
import { chatApi, type ChatSource } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn, formatDate, formatTL } from "@/lib/utils";

interface Msg {
  role: "user" | "assistant";
  text: string;
  sources?: ChatSource[];
  error?: boolean;
}

const SUGGESTIONS = [
  "How much did I spend on groceries last month, and what was my most expensive item?",
  "Which spending category did I spend the most on this month?",
  "How much did I spend at restaurants over the last three months?",
];

export function ChatBox() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs, busy]);

  async function ask(question: string) {
    if (!question.trim() || busy) return;

    setMsgs((messages) => [
      ...messages,
      { role: "user", text: question },
    ]);
    setText("");
    setBusy(true);

    try {
      const response = await chatApi.ask(question);

      setMsgs((messages) => [
        ...messages,
        {
          role: "assistant",
          text: response.answer,
          sources: response.sources,
        },
      ]);
    } catch (e) {
      setMsgs((messages) => [
        ...messages,
        {
          role: "assistant",
          text:
            e instanceof Error
              ? e.message
              : "Unable to get a response. Please try again.",
          error: true,
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  const submit = (e: FormEvent) => {
    e.preventDefault();
    ask(text);
  };

  return (
    <div className="flex h-[calc(100vh-11rem)] min-h-[420px] flex-col rounded-xl border border-paper-line bg-white md:h-[calc(100vh-9rem)]">
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {!msgs.length && (
          <div>
            <p className="mb-3 text-sm text-ink-soft">
              Ask questions about your spending. All figures are calculated
              from your database, not estimated.
            </p>

            <div className="flex flex-col gap-2">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => ask(suggestion)}
                  className="rounded-lg border border-paper-line px-3 py-2 text-left text-sm hover:bg-paper"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {msgs.map((message, index) => (
          <div
            key={index}
            className={cn(
              "flex",
              message.role === "user" ? "justify-end" : "justify-start"
            )}
          >
            <div
              className={cn(
                "max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm",
                message.role === "user"
                  ? "bg-brand text-white"
                  : message.error
                    ? "bg-bad-tint text-bad"
                    : "bg-paper"
              )}
            >
              {message.text}

              {!!message.sources?.length && (
                <details className="mt-2 text-xs text-ink-soft">
                  <summary className="cursor-pointer font-semibold">
                    Source receipts ({message.sources.length})
                  </summary>
                  <ul className="mt-1 space-y-0.5">
                    {message.sources.map((source) => (
                      <li key={source.receipt_id}>
                        {source.merchant_name} ·{" "}
                        {formatDate(source.receipt_date)} ·{" "}
                        {formatTL(source.total_amount)}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          </div>
        ))}

        {busy && (
          <div className="text-sm text-ink-faint">
            AI Assistant is thinking...
          </div>
        )}

        <div ref={end} />
      </div>

      <form
        onSubmit={submit}
        className="flex gap-2 border-t border-paper-line p-3"
      >
        <Input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Ask a question about your spending..."
          maxLength={1000}
          aria-label="Your question"
        />
        <Button
          type="submit"
          disabled={busy || !text.trim()}
          aria-label="Send message"
        >
          <Send size={16} />
        </Button>
      </form>
    </div>
  );
}
