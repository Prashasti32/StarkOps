export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: { extend: {
    colors: { base: "#09090b", card: "#121215", line: "#27272a", ok: "#10b981", warn: "#f59e0b", bad: "#f43f5e" },
    fontFamily: { sans: ["IBM Plex Sans", "system-ui", "sans-serif"], mono: ["IBM Plex Mono", "Consolas", "monospace"] },
  } },
};
