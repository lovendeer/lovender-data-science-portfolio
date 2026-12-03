import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  base: "./",
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (/node_modules\/(react|react-dom|scheduler)\//.test(id))
            return "react-vendor";
          if (
            /node_modules\/(recharts|recharts-scale|victory-vendor|d3-[^/]+)\//.test(
              id,
            )
          )
            return "charts";
        },
      },
    },
  },
});
