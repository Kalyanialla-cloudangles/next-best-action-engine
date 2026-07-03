import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        configure: (proxy) => {
          proxy.on('error', (err: any, _req, res) => {
            if (err.code === 'ECONNREFUSED' || err.code === 'ECONNRESET' || err.code === 'ETIMEDOUT') {
              console.warn('  ⚠ Backend is not running (http://localhost:8000). Start it first.')
              if (res && typeof (res as any).writeHead === 'function') {
                (res as any).writeHead(503, { 'Content-Type': 'application/json' })
                ;(res as any).end(JSON.stringify({ detail: 'Backend server is not running. Please start the backend.' }))
              }
              return
            }
            console.error('Proxy error:', err.message)
          })
        },
      },
    },
  },
})
