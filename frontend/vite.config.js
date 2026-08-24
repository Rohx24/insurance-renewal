import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In dev, proxy /api -> the FastAPI backend so the frontend can use a single
// relative base URL (which nginx also serves in the Docker build).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
