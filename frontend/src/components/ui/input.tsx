import { forwardRef, type InputHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(({ className, ...p }, ref) => (
  <input ref={ref} className={cn("w-full rounded-lg border border-paper-line bg-white px-3 py-2.5 text-sm placeholder:text-ink-faint", className)} {...p} />
));
Input.displayName = "Input";
