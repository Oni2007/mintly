import { defineConfig } from "@playwright/test";

// Smoke test of the demo flow against the RUNNING app (docker compose up).
//
//   cd frontend
//   npm install
//   npx playwright install chromium     (once; or use a browser you already have, see below)
//   npm run e2e
//
// To skip the browser download, use an installed browser instead:
//   Windows PowerShell:  $env:PW_CHANNEL = "msedge"; npm run e2e
//   Mac/Linux:           PW_CHANNEL=chrome npm run e2e
//
// If the frontend is not on port 5173:  BASE_URL=http://localhost:5174 npm run e2e
export default defineConfig({
  testDir: "./e2e",
  // Generous limits: a local Ollama model can take a minute to answer the first question.
  timeout: 420_000,
  expect: { timeout: 15_000 },
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: process.env.BASE_URL ?? "http://localhost:5173",
    channel: process.env.PW_CHANNEL || undefined,
    viewport: { width: 1280, height: 800 },
    trace: "retain-on-failure",
  },
});
