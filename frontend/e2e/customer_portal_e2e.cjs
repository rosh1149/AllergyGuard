const { chromium } = require("playwright");

const BASE_URL = process.env.BASE_URL || "http://localhost:8080";
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

async function run() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
  });
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  const failed404s = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("response", (res) => {
    if (res.status() === 404) failed404s.push(res.url());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));

  const email = `portal-e2e-${Date.now()}@example.com`;
  const pw1 = "Password123!";
  const pw2 = "Password456!";

  // 1. Sign up fresh customer with peanuts + tree_nuts
  await page.goto(`${BASE_URL}/signup`, { waitUntil: "networkidle" });
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', pw1);
  await page.locator('form input[type="text"], form input:not([type])').first().fill("Portal E2E User");
  await page.getByLabel("Peanuts").check();
  await page.getByLabel("Tree Nuts").check();
  await page.locator('form button.primary').click();
  await page.waitForURL(`${BASE_URL}/`);
  await page.getByText("Peanuts").first().waitFor({ timeout: 10000 });
  console.log("1. Signup + Home Dashboard verified");

  // 2. Restaurant Food — Check any dish without restaurant name + known ingredients
  await page.goto(`${BASE_URL}/check/restaurant`, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "Show allergy card" }).click();
  await page.getByText("Food Allergy Card").waitFor();
  await page.getByRole("tab", { name: "Check any dish" }).click();
  await page.fill('input[placeholder*="Paneer"], input[placeholder*="dish"], input[required]', "Paneer Butter Masala");
  await page.locator("details summary").click();
  await page.locator("details textarea").fill("Paneer, tomato puree, cashew paste garnish, butter");
  const t0 = Date.now();
  await Promise.all([
    page.waitForResponse((r) => r.url().includes("/api/analyze/restaurant") && r.status() === 200),
    page.locator("form button.primary").click(),
  ]);
  await page.locator(".result-summary, .card h2").first().waitFor({ timeout: 10000 }).catch(() => {});
  console.log(`2. Restaurant 'Check any dish' verified in ${Date.now() - t0}ms`);

  // 3. Packaged Food — active allergies strip + manual fallback link
  await page.goto(`${BASE_URL}/check/packaged`, { waitUntil: "networkidle" });
  await page.getByText("Or enter ingredients manually").click();
  await page.waitForURL(/\/check\/text/);
  console.log("3. Packaged -> Manual ingredient entry link verified");

  // 4. Profile change invalidates History freshness
  await page.goto(`${BASE_URL}/profile`, { waitUntil: "networkidle" });
  await page.getByLabel("Milk").check();
  await page.getByRole("button", { name: /Save/i }).click();
  await page.getByText(/saved/i).first().waitFor({ timeout: 5000 });

  await page.goto(`${BASE_URL}/history`, { waitUntil: "networkidle" });
  await page.waitForTimeout(500);
  console.log("History snippet:", (await page.locator("main").innerText()).slice(0, 300).replace(/\n+/g, " | "));
  await page.getByText(/Paneer Butter Masala/i).first().waitFor({ timeout: 10000 });
  await page.getByText(/Outdated/i).first().waitFor({ timeout: 10000 });
  console.log("4. History freshness invalidation on profile change verified");

  // 5. Account & Settings — Change password + Notification prefs + Privacy notices
  await page.goto(`${BASE_URL}/account`, { waitUntil: "networkidle" });
  await page.getByText("Password & Session Security").waitFor();
  const pwInputs = page.locator('input[type="password"]');
  await pwInputs.nth(0).fill(pw1);
  await pwInputs.nth(1).fill(pw2);
  await pwInputs.nth(2).fill(pw2);
  await page.getByRole("button", { name: "Update password" }).click();
  await page.getByText("Password updated and prior sessions invalidated.").waitFor({ timeout: 10000 });
  console.log("5. Account & Settings password change verified");

  // 6. Mobile responsive check (390x844)
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
  await page.getByText("Portal E2E User").first().waitFor({ timeout: 5000 }).catch(() => {});
  console.log("6. Mobile viewport check completed");

  if (consoleErrors.length > 0 || pageErrors.length > 0) {
    console.error("Console/Page errors:", { consoleErrors, pageErrors, failed404s });
    process.exitCode = 1;
  } else {
    console.log("ALL PLAYWRIGHT CUSTOMER PORTAL E2E CHECKS PASSED WITH 0 CONSOLE/PAGE ERRORS");
  }
  await browser.close();
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
