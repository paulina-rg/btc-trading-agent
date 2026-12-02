import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1', port: 5173, strictPort: true,
    allowedHosts: ['localhost'],
    headers: { 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY' },
    proxy: {
      '^/api/v1/(health|auth/(login|session|logout)|dashboard(?:/decisions/[a-fA-F0-9-]{36}|/history/(decisions|orders|equity|events))?|agent/(status|start|pause|stop)|market/snapshot|portfolio|decisions|orders|equity|events)(?:\\?.*)?$': {
        target: 'http://127.0.0.1:8000', changeOrigin: false,
      },
    },
  },
  preview: { host: '127.0.0.1', port: 4173, strictPort: true },
})
