import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "tests/ui",
  timeout: 30_000,
  expect: {
    timeout: 10_000
  },
  webServer: {
    command: "npm --workspace @apex/apex-ui run dev -- --host 127.0.0.1 --port 5183 --strictPort",
    url: "http://127.0.0.1:5183",
    reuseExistingServer: !process.env.CI,
    env: { VITE_APEX_FIXTURES: "1" }
  },
  use: {
    baseURL: "http://127.0.0.1:5183",
    trace: "on-first-retry",
    screenshot: "only-on-failure"
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] }
    }
  ]
});
