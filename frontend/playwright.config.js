import { defineConfig, devices } from '@playwright/test'

// End-to-end checks against the local dev bench only (dev/bench.sh up). They change the dev site's stock.
export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 60_000,
  workers: 1,
  use: { baseURL: process.env.OPS_URL || 'http://localhost:8000', trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  projects: [{ name: 'phone', use: { ...devices['Pixel 7'] } }],
})
