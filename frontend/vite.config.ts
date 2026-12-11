import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// `/v1` goes to the API when it runs (make dev). The recorded demo needs no API.
// EXCELRAG_API_URL moves it when another app already uses port 8000.
const apiUrl = process.env.EXCELRAG_API_URL ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, proxy: { "/v1": apiUrl } },
});
