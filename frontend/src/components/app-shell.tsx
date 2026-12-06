"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, LogOut, MessageSquare, UploadCloud } from "lucide-react";
import { useRequireAuth } from "@/lib/auth-context";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/upload", label: "Upload Receipt", icon: UploadCloud },
  { href: "/chat", label: "AI Assistant", icon: MessageSquare },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useRequireAuth();
  const path = usePathname();

  if (loading || !user) {
    return <div className="p-8 text-ink-soft">Loading...</div>;
  }

  return (
    <div className="min-h-screen md:flex">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-paper-line bg-white p-5 md:flex">
        <div className="mb-8 text-xl font-extrabold tracking-tight text-brand">
          FinSight AI
        </div>

        <nav className="flex flex-1 flex-col gap-1">
          {NAV.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-semibold",
                path === href
                  ? "bg-brand-tint text-brand"
                  : "text-ink-soft hover:bg-paper"
              )}
            >
              <Icon size={18} />
              {label}
            </Link>
          ))}
        </nav>

        <div className="border-t border-paper-line pt-4 text-sm">
          <div className="truncate font-semibold">
            {user.full_name || user.email}
          </div>
          <button
            onClick={logout}
            className="mt-2 flex items-center gap-2 text-ink-soft hover:text-bad"
          >
            <LogOut size={16} />
            Sign Out
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 px-4 pb-24 pt-6 md:px-8 md:pb-10">
        {children}
      </main>

      <nav className="fixed inset-x-0 bottom-0 z-10 flex border-t border-paper-line bg-white md:hidden">
        {NAV.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className={cn(
              "flex flex-1 flex-col items-center gap-1 py-2.5 text-xs font-semibold",
              path === href ? "text-brand" : "text-ink-soft"
            )}
          >
            <Icon size={20} />
            {label}
          </Link>
        ))}

        <button
          onClick={logout}
          className="flex flex-1 flex-col items-center gap-1 py-2.5 text-xs font-semibold text-ink-soft"
        >
          <LogOut size={20} />
          Sign Out
        </button>
      </nav>
    </div>
  );
}
