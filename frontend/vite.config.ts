import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const backendHttp = process.env.OPTIFORGE_BACKEND_HTTP || 'http://127.0.0.1:8000';
const backendWs = process.env.OPTIFORGE_BACKEND_WS || 'ws://127.0.0.1:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: backendHttp,
        changeOrigin: true,
      },
      '/ws': {
        target: backendWs,
        ws: true,
      },
    },
  },
});
