import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath } from "node:url";

// No proxy or backend commands in WEB.2C. WEB.2D must validate original Host/Origin
// before any controlled upstream rewrite; do not enable broad CORS or public binding.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: { host: "127.0.0.1", port: 5173, strictPort: true, cors: false },
  preview: { host: "127.0.0.1", port: 4173, strictPort: true, cors: false },
  build: { sourcemap: false },
});
