const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { defineConfig } = require("@playwright/test");

const frontendUrl = process.env.E2E_BASE_URL || "http://127.0.0.1:4173";
const apiUrl = process.env.E2E_API_URL || "http://127.0.0.1:8000";

const frontendParsed = new URL(frontendUrl);
const frontendHost = frontendParsed.hostname;
const frontendPort =
  frontendParsed.port || (frontendParsed.protocol === "https:" ? "443" : "80");

const apiParsed = new URL(apiUrl);
const apiHost = apiParsed.hostname;
const apiPort =
  apiParsed.port || (apiParsed.protocol === "https:" ? "443" : "80");

const dbPath =
  process.env.E2E_DB_PATH ||
  path.join(os.tmpdir(), `app-motoboy-e2e-${process.pid}.sqlite3`);
process.env.E2E_DB_PATH = dbPath;

if (!process.env.TEST_WORKER_INDEX && !process.env.E2E_DB_CLEANED) {
  process.env.E2E_DB_CLEANED = "1";
  for (const sufixo of ["", "-journal", "-wal", "-shm"]) {
    try {
      fs.rmSync(`${dbPath}${sufixo}`, { force: true });
    } catch {
      // Ignora caso não exista ou esteja em uso por servidor reaproveitado.
    }
  }
}

const sqliteUrl = `sqlite:///${dbPath.replace(/\\/g, "/")}`;

module.exports = defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  reporter: "list",
  globalTeardown: require.resolve("./e2e/global-teardown.js"),
  use: {
    baseURL: frontendParsed.origin,
    browserName: "chromium",
    headless: true,
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: `python -m http.server ${frontendPort} --bind ${frontendHost} --directory frontend`,
      url: frontendUrl,
      reuseExistingServer: !process.env.CI,
      timeout: 15_000,
    },
    {
      command: `python -c "import subprocess, sys; subprocess.check_call([sys.executable, '-m', 'alembic', 'upgrade', 'head']); sys.exit(subprocess.call([sys.executable, '-m', 'uvicorn', 'backend.app.main:app', '--host', '${apiHost}', '--port', '${apiPort}']))"`,
      url: `${apiParsed.origin}/`,
      reuseExistingServer: !process.env.CI,
      timeout: 20_000,
      env: {
        ...process.env,
        DATABASE_URL: sqliteUrl,
        SECRET_KEY: "chave-teste-e2e-playwright-fase4-com-mais-de-32-bytes",
        ACCESS_TOKEN_TIME: "30",
        ENV: "development",
        CORS_ALLOWED_ORIGINS: frontendParsed.origin,
        RATE_LIMIT_AUTH: "100/minute",
        RATE_LIMIT_CREATE: "100/minute",
      },
    },
  ],
});
