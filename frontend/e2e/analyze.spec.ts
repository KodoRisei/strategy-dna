import { test, expect, Page } from "@playwright/test";
import * as path from "path";
import * as fs from "fs";
import * as os from "os";

const DEMO_EMAIL = "demo@strategydna.ai";
const DEMO_PASSWORD = "demo";

async function login(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(DEMO_EMAIL);
  await page.getByLabel("Password").fill(DEMO_PASSWORD);
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 15_000 });
}

test.describe("Analyze flow", () => {
  test("analyze page shows upload zone", async ({ page }) => {
    await login(page);
    await page.goto("/analyze");
    await expect(page.getByText(/drop.*file|upload/i)).toBeVisible({ timeout: 10_000 });
  });

  test("can upload a CSV file and start analysis", async ({ page }) => {
    await login(page);
    await page.goto("/analyze");

    // Create a minimal synthetic equity CSV
    const csv = [
      "date,equity",
      "2023-01-02,10000",
      "2023-01-03,10050",
      "2023-01-04,10120",
      "2023-01-05,10080",
      "2023-01-06,10200",
    ].join("\n");

    const tmpFile = path.join(os.tmpdir(), "test_equity.csv");
    fs.writeFileSync(tmpFile, csv);

    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(tmpFile);

    // File preview should appear
    await expect(page.getByText(/test_equity\.csv/i)).toBeVisible({ timeout: 5_000 });

    // Start analysis
    await page.getByRole("button", { name: /analyz|start/i }).click();

    // Should navigate to the pipeline tracker page
    await expect(page).toHaveURL(/\/analyze\/[a-f0-9-]{36}$/, { timeout: 15_000 });

    fs.unlinkSync(tmpFile);
  });

  test("dashboard shows analysis in history after creation", async ({ page }) => {
    await login(page);

    // Create analysis via API
    const apiBase = process.env.PLAYWRIGHT_API_URL || "http://localhost:8000";
    const loginRes = await page.request.post(`${apiBase}/v1/auth/login`, {
      data: { email: DEMO_EMAIL, password: DEMO_PASSWORD },
    });
    const { access_token } = await loginRes.json();

    await page.request.post(`${apiBase}/v1/analyses`, {
      headers: { Authorization: `Bearer ${access_token}` },
    });

    await page.goto("/dashboard");
    await expect(page.locator(".panel").first()).toBeVisible({ timeout: 10_000 });
  });
});
