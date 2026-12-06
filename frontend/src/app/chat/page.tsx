"use client";
import { AppShell } from "@/components/app-shell";
import { ChatBox } from "@/components/chat-box";

export default function ChatPage() {
  return (
    <AppShell>
      <h1 className="mb-4 text-2xl font-bold">AI Assistant</h1>
      <ChatBox />
    </AppShell>
  );
}
