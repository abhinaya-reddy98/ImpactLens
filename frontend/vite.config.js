import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const api = process.env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000';
const proxy = { '/api': api, '/health': api };

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy },
  preview: { port: 4173, proxy },
  build: {
    rollupOptions: {
      output: { manualChunks: { charts: ['recharts'], react: ['react', 'react-dom', 'react-router-dom'] } },
    },
  },
});
