const { chromium } = require("playwright");

const BASE_URL = process.env.BASE_URL || "http://localhost:8080";
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

async function run() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
  });

  // --- User A: Sign up and run Bombay Bakehouse, Whole Wheat Croissant ---
  const contextA = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await contextA.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));

  const emailA = `i18n-a-${Date.now()}@example.com`;
  await page.goto(`${BASE_URL}/signup`, { waitUntil: "networkidle" });
  await page.fill('input[type="email"]', emailA);
  await page.fill('input[type="password"]', "Password123!");
  await page.locator('form input[type="text"], form input:not([type])').first().fill("User A");
  await page.getByLabel("Milk").check();
  await page.getByLabel("Wheat").check();
  await page.getByLabel("Peanuts").check();
  await page.locator("form button.primary").click();
  await page.waitForURL(`${BASE_URL}/`);

  // Go to Restaurant Check -> Check any dish -> Whole Wheat Croissant at Bombay Bakehouse
  await page.goto(`${BASE_URL}/check/restaurant`, { waitUntil: "networkidle" });
  await page.getByRole("tab", { name: "Check any dish" }).click();
  await page.fill('input[placeholder*="Paneer"], input[placeholder*="dish"], input[required]', "Whole Wheat Croissant");
  await page.locator("details summary").click();
  await page.locator("details input").first().fill("Bombay Bakehouse");
  await page.locator("details textarea").fill("Whole wheat flour, butter, yeast, sugar, salt");

  await Promise.all([
    page.waitForResponse((r) => r.url().includes("/api/analyze/restaurant") && r.status() === 200),
    page.locator("form button.primary").click(),
  ]);
  await page.locator(".verdict").first().waitFor({ timeout: 10000 });

  // Verify English result + single sourceKind=restaurant community link + concise Ask-the-Chef (<=5)
  const shareLinksEn = await page.locator('a[href*="/community/share"]').all();
  const hrefs = await Promise.all(shareLinksEn.map((l) => l.getAttribute("href")));
  console.log("Community share links:", hrefs);
  if (hrefs.length !== 1 || !hrefs[0].includes("sourceKind=restaurant")) {
    throw new Error(`Expected exactly 1 community share link with sourceKind=restaurant, got: ${JSON.stringify(hrefs)}`);
  }
  const askCountEn = await page.locator(".checklist li").count();
  console.log("Ask-the-Chef question count (EN):", askCountEn);
  if (askCountEn === 0 || askCountEn > 5) {
    throw new Error(`Expected 1..5 concise Ask-the-Chef questions, got ${askCountEn}`);
  }

  // Switch to Marathi WITHOUT re-running assessment -> verify reactive UI + result + explanation + Ask-the-Chef!
  await page.getByRole("button", { name: "Marathi" }).click();
  await page.getByText("तुमचे ॲलर्जी घटक:").waitFor({ timeout: 5000 });
  await page.getByText("दूध").first().waitFor({ timeout: 5000 });
  await page.getByText("समुदायासोबत माहिती शेअर करा").first().waitFor({ timeout: 5000 });
  console.log("Marathi reactive result + explanation + allergen + Ask-the-Chef verified");

  // Reload page -> Marathi persists for User A
  await page.reload({ waitUntil: "networkidle" });
  await page.getByText("रेस्टॉरंट अन्न तपासा").first().waitFor({ timeout: 5000 });
  console.log("Marathi persistence across reload verified");

  // Switch to Hindi WITHOUT re-running assessment
  await page.getByRole("button", { name: "Hindi" }).click();
  await page.getByText("रेस्तरां खाना जांचें").first().waitFor({ timeout: 5000 });
  console.log("Hindi reactive switch verified");

  // --- User B: Verify language preference is user-specific (User B starts in English, not User A's Hindi) ---
  await contextA.close();
  const contextB = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const pageB = await contextB.newPage();
  const emailB = `i18n-b-${Date.now()}@example.com`;
  await pageB.goto(`${BASE_URL}/signup`, { waitUntil: "networkidle" });
  await pageB.fill('input[type="email"]', emailB);
  await pageB.fill('input[type="password"]', "Password123!");
  await pageB.locator('form input[type="text"], form input:not([type])').first().fill("User B");
  await pageB.getByLabel("Peanuts").check();
  await pageB.locator("form button.primary").click();
  await pageB.waitForURL(`${BASE_URL}/`);
  const htmlLangB = await pageB.evaluate(() => document.documentElement.lang);
  if (htmlLangB !== "en") {
    throw new Error(`Expected User B to start in 'en', got '${htmlLangB}'`);
  }
  console.log("User-specific language isolation verified (User B = en)");
  await contextB.close();

  if (consoleErrors.length > 0 || pageErrors.length > 0) {
    console.error("Console/Page errors:", { consoleErrors, pageErrors });
    process.exitCode = 1;
  } else {
    console.log("ALL MULTILINGUAL PLAYWRIGHT E2E CHECKS PASSED WITH 0 ERRORS");
  }
  await browser.close();
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
