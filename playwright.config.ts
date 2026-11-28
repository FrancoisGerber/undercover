import { defineConfig } from "@playwright/test";

const backend = "http://127.0.0.1:8001";
const database = `e2e/.tmp/undercover-${Date.now().toString()}.db`;

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: "http://localhost:5173" },
  webServer: [
    {
      command: "uv run -m uvicorn backend.main:app --port 8001",
      url: `${backend}/api/health`,
      reuseExistingServer: false,
      env: { UNDERCOVER_DB: database },
    },
    {
      command: "npx vite dashboard --port 5173 --strictPort",
      url: "http://localhost:5173",
      reuseExistingServer: false,
      env: { BACKEND_URL: backend },
    },
  ],
});
