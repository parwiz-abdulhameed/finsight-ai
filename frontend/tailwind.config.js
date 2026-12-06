/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: "#12202B", soft: "#4A5A68", faint: "#7D8C99" },
        paper: { DEFAULT: "#F1F4F6", line: "#DDE3E8" },
        brand: { DEFAULT: "#0B6E7F", dark: "#09525F", tint: "#E3F1F3" },
        signal: { DEFAULT: "#D98A12", tint: "#FBF0DC" },
        ok: { DEFAULT: "#2E8B6A", tint: "#E1F3EB" },
        bad: { DEFAULT: "#C4452D", tint: "#FBE7E2" },
      },
      fontFamily: { sans: ["var(--font-manrope)", "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
};
