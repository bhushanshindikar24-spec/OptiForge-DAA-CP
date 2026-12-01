import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  timeout: 30000,
  expect: {
    timeout: 7000,
  },
  fullyParallel: false,
  reporter: 'list',
  use: {
    baseURL: 'http://localhost:4174',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  webServer: [
    {
      command: 'python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001',
      port: 8001,
      reuseExistingServer: false,
      timeout: 20000,
      cwd: '..',
    },
    {
      command: 'npm run preview -- --port 4174',
      port: 4174,
      reuseExistingServer: false,
      timeout: 20000,
      env: {
        OPTIFORGE_BACKEND_HTTP: 'http://127.0.0.1:8001',
        OPTIFORGE_BACKEND_WS: 'ws://127.0.0.1:8001',
      },
    },
  ],
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
