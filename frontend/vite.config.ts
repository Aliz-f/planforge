import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath } from "node:url";
import { localApiProxy, upstreamPort } from "./dev/localProxy.ts";

export default defineConfig({
  plugins: [{name:"planforge-local-api",configureServer(server){server.middlewares.use(localApiProxy(upstreamPort(process.env.PLANFORGE_UI_PORT)));}},react(),tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: { host: "127.0.0.1", port: 5173, strictPort: true, cors: false },
  preview: { host: "127.0.0.1", port: 4173, strictPort: true, cors: false },
  build: { sourcemap: false },
});
