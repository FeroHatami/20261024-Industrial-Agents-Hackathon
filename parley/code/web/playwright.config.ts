import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  workers: 1,
  reporter: "list",
  use: { baseURL: "http://localhost:8011", viewport: { width: 1440, height: 900 }, screenshot: "only-on-failure" },
  webServer: {
    command:
      "rm -rf /tmp/parley-e2e && cd ../parley && PARLEY_VAR=/tmp/parley-e2e SIM_DEMO_DELAY_S=0.6 LLM_ENABLED=0 .venv/bin/python -m parley.cli serve --port 8011",
    url: "http://localhost:8011/api/health",
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
