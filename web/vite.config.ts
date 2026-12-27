import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  // Relative paths, so the build works under any GitHub Pages sub-path.
  base: "./",
  plugins: [react()],
  worker: { format: "es" },
  optimizeDeps: { exclude: ["pyodide"] },
  // The worker imports the Python sources from ../engine.
  server: { fs: { allow: [".."] } },
});
