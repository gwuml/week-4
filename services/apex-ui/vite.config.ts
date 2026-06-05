import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: {
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        manualChunks: {
          reactflow: ["reactflow"],
          motion: ["framer-motion"]
        }
      }
    }
  },
  server: {
    host: "127.0.0.1",
    port: 5183,
    strictPort: true
  },
  preview: {
    host: "127.0.0.1",
    port: 4183,
    strictPort: true
  }
});
