import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export const cn = (...i: ClassValue[]) => twMerge(clsx(i));

export const formatTL = (n: number | null | undefined) =>
  `₺${new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(n ?? 0)}`;

export const formatDate = (d: string | null | undefined) =>
  d
    ? new Date(
        d + (d.length === 10 ? "T00:00:00" : "")
      ).toLocaleDateString("en-US", {
        day: "numeric",
        month: "short",
        year: "numeric",
      })
    : "—";

export const CATEGORY_LABELS: Record<string, string> = {
  Market: "Groceries",
  "Yeme-İçme": "Food & Dining",
  Fatura: "Utilities",
  "Ulaşım": "Transportation",
  Giyim: "Clothing",
  Diğer: "Other",

  // Legacy or already translated values
  Groceries: "Groceries",
  "Food & Dining": "Food & Dining",
  Utilities: "Utilities",
  Transportation: "Transportation",
  Clothing: "Clothing",
  Other: "Other",
};

export const formatCategory = (category: string) =>
  CATEGORY_LABELS[category] ?? category;

export const CATEGORY_COLORS: Record<string, string> = {
  Market: "#0B6E7F",
  Groceries: "#0B6E7F",
  "Yeme-İçme": "#D98A12",
  "Food & Dining": "#D98A12",
  Fatura: "#5B6CC9",
  Utilities: "#5B6CC9",
  "Ulaşım": "#2E8B6A",
  Transportation: "#2E8B6A",
  Giyim: "#B5497A",
  Clothing: "#B5497A",
  Diğer: "#7D8C99",
  Other: "#7D8C99",
};
