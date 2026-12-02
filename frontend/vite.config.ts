import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // listen on 0.0.0.0 so the browser can reach Vite inside Docker
    port: 5173,
    strictPort: true,
    // File-change events do not cross from Windows/macOS into a Docker
    // container, so poll for changes to keep hot reload working.
    watch: { usePolling: true, interval: 300 },
  },
});
