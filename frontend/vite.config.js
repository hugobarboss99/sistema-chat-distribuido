import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Para desenvolvimento local (npm run dev), encaminha /api e /ws para o gateway.
// Em produção (Docker), o build estático é servido pelo Nginx e usa caminhos relativos.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://localhost:8080",
      "/ws": { target: "ws://localhost:8080", ws: true },
    },
  },
});
