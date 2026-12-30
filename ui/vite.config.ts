import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  base: './',
  // Built into the plugin and committed, so using Steno needs no Node. Fixed names keep the changes small.
  build: {
    outDir: '../plugin/ui',
    emptyOutDir: true,
    assetsInlineLimit: 0,
    rolldownOptions: { output: { entryFileNames: 'steno.js', chunkFileNames: '[name].js', assetFileNames: '[name][extname]' } },
  },
  // 'npm run dev' uses a page that's already running: STENO_PAGE=http://127.0.0.1:<port> npm run dev, then add its #<key>.
  server: { proxy: { '/api': { target: process.env.STENO_PAGE, changeOrigin: true } } },
})
