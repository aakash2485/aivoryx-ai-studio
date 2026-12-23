import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#05070D",
        surface: "#0B1020",
        electric: "#00D4FF",
        neon: "#8B5CF6",
        cyanGlow: "#22D3EE",
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        display: ["var(--font-space)", "var(--font-inter)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        glass: "0 8px 32px rgba(0, 0, 0, 0.35)",
        electric: "0 0 28px rgba(0, 212, 255, 0.25)",
        neon: "0 0 28px rgba(139, 92, 246, 0.28)",
      },
    },
  },
  plugins: [],
};

export default config;
