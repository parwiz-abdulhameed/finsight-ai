"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { login, register } = useAuth();
  const router = useRouter();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const isLogin = mode === "login";

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);

    try {
      if (isLogin) {
        await login(email, password);
      } else {
        await register(email, password, name);
      }

      router.replace("/dashboard");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "An unexpected error occurred. Please try again."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-6 py-10">
      <h1 className="text-3xl font-extrabold tracking-tight text-brand">
        FinSight AI
      </h1>

      <p className="mb-8 mt-2 text-ink-soft">
        Upload your receipts, understand your spending, and chat with your financial data.
      </p>

      <form
        onSubmit={submit}
        className="space-y-4 rounded-xl border border-paper-line bg-white p-6"
      >
        <h2 className="text-lg font-semibold">
          {isLogin ? "Welcome Back" : "Create Your Account"}
        </h2>

        {!isLogin && (
          <label className="block text-sm font-medium">
            Full Name
            <Input
              className="mt-1"
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoComplete="name"
              required
            />
          </label>
        )}

        <label className="block text-sm font-medium">
          Email Address
          <Input
            className="mt-1"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
          />
        </label>

        <label className="block text-sm font-medium">
          Password
          <Input
            className="mt-1"
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={isLogin ? "current-password" : "new-password"}
          />
        </label>

        {error && (
          <p
            role="alert"
            className="rounded-lg bg-bad-tint px-3 py-2 text-sm text-bad"
          >
            {error}
          </p>
        )}

        <Button type="submit" disabled={busy}>
          {busy
            ? "Please wait..."
            : isLogin
              ? "Sign In"
              : "Create Account"}
        </Button>
      </form>

      <p className="mt-4 text-center text-sm text-ink-soft">
        {isLogin ? "Don't have an account? " : "Already have an account? "}
        <Link
          className="font-semibold text-brand"
          href={isLogin ? "/register" : "/login"}
        >
          {isLogin ? "Sign Up" : "Sign In"}
        </Link>
      </p>
    </main>
  );
}
