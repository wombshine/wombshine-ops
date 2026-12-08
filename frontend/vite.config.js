import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'
import { fileURLToPath } from 'url'

const here = path.dirname(fileURLToPath(import.meta.url))

// Built into the app's public folder; scripts/copy-html.mjs turns index.html into the /ops page
// (wombshine_ops/www/ops.html), which Frappe renders with the CSRF token and boot data.
export default defineConfig({
  plugins: [vue()],
  resolve: { alias: { '@': path.resolve(here, 'src') } },
  server: {
    port: 8080,
    proxy: { '^/(api|assets|files|login|desk|app|handbook|ops_labels)': 'http://localhost:8000' },
  },
  build: {
    outDir: path.resolve(here, '../wombshine_ops/public/frontend'),
    emptyOutDir: true,
    target: 'es2020',
  },
  test: { include: ['tests/unit/**/*.test.js'] },
})
