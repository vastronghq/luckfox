import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "path";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    proxy: {
      // 转发视频流接口
      "/video": "http://127.0.0.1:5000",

      // 转发所有以 /api 开头的请求
      "/api": {
        target: "http://127.0.0.1:5000",
        changeOrigin: true,
        // rewrite: (path) => path.replace(/^\/api/, '')
        // 注意：如果你 Flask 路由写的是 @app.route("/api/...")，就不需要上面这行 rewrite
      },
    },
  },
});
