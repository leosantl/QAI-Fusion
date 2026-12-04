import path from "node:path";
import { defineConfig, devices } from "@playwright/test";

const apiDir = path.resolve(__dirname, "../../apps/api");
const webDir = path.resolve(__dirname, "../../apps/web");
const chromiumExecutable =
  process.env.PLAYWRIGHT_CHROMIUM_PATH ?? "/opt/pw-browsers/chromium";

export default defineConfig({
  testDir: "./specs",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: "http://localhost:3100",
    trace: "off",
    launchOptions: {
      executablePath: chromiumExecutable,
      args: ["--no-sandbox"],
    },
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: [
    {
      command: "./.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8100",
      cwd: apiDir,
      url: "http://localhost:8100/health",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
      env: {
        ...process.env,
        CORS_ALLOWED_ORIGINS: "http://localhost:3100",
      },
    },
    {
      command: "npm run dev -- --port 3100",
      cwd: webDir,
      url: "http://localhost:3100",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
      env: {
        ...process.env,
        NEXT_PUBLIC_API_URL: "http://localhost:8100/api/v1",
      },
    },
  ],
});
