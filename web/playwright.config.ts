import { defineConfig, devices } from "@playwright/test";

const PORT = Number(process.env.E2E_PORT ?? 4173);
// the production build, served from the sub-path it is published at
const URL = `http://127.0.0.1:${PORT}/line-three/`;

export default defineConfig({
  testDir: "e2e",
  timeout: 240_000,
  expect: { timeout: 20_000 },
  fullyParallel: true,
  workers: 2,
  reporter: [["list"]],
  outputDir: "test-results/artifacts",
  use: {
    ...devices["Desktop Chrome"],
    // the installed Google Chrome; Playwright's own browser is not needed
    channel: "chrome",
    viewport: { width: 1440, height: 900 },
    baseURL: URL,
    trace: "off",
  },
  webServer: {
    command: `npm run build && npx vite preview --bypass-lock --host 127.0.0.1 --port ${PORT} --strictPort`,
    url: URL,
    reuseExistingServer: false,
    timeout: 180_000,
  },
});
