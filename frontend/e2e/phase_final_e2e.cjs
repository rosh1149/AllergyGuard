const { chromium } = require("playwright");
const path = require("path");

const BASE = process.env.E2E_BASE_URL || "http://localhost:8080";
const CHROME_PATH =
  process.env.CHROMIUM_EXECUTABLE_PATH ||
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

(async () => {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
  });
  const errors = [];
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("pageerror", (e) => errors.push(String(e)));

  // 1. Login as demo customer
  await page.goto(BASE + "/");
  await page.waitForURL(/\/login/);
  await page.fill('input[type="email"]', "customer@demo.allergyguard.app");
  await page.fill('input[type="password"]', "Demo1234!");
  await page.click('button:has-text("Sign in")');
  await page.waitForSelector("#home-hero-title");
  console.log("E2E_STEP_1_LOGIN: OK");

  // 2. Text analysis
  await page.goto(BASE + "/check/text");
  await page.fill("textarea", "Ingredients: wheat flour, whey powder, sugar");
  await page.click("form button.primary");
  await page.waitForSelector(".verdict");
  const textVerdict = await page.locator(".verdict h2").innerText();
  console.log("E2E_STEP_2_TEXT_VERDICT:", textVerdict);

  // 3. Packaged-food single photo (Tara Dairy Strawberry Milk Drink)
  await page.goto(BASE + "/check/packaged");
  const milkPhoto = path.resolve(__dirname, "../../test-dataset/food-products/07_strawberry_milk_drink.jpg");
  await page.setInputFiles('.photo-add input', milkPhoto);
  await page.waitForSelector(".photo img");
  await page.click("form button.primary");
  await page.waitForSelector(".verdict", { timeout: 90000 });
  const pkgVerdict = await page.locator(".verdict h2").innerText();
  console.log("E2E_STEP_3_PACKAGED_SINGLE:", pkgVerdict);

  // 4. Packaged-food mixed-product rejection
  const soupPhoto = path.resolve(__dirname, "../../test-dataset/food-products/05_creamy_instant_soup_mix.jpg");
  const sesamePhoto = path.resolve(__dirname, "../../test-dataset/food-products/06_roasted_sesame_crackers.jpg");
  await page.goto(BASE + "/check/packaged");
  await page.setInputFiles('.photo-add input', [soupPhoto, sesamePhoto, milkPhoto]);
  await page.click("form button.primary");
  await page.waitForSelector("text=Different products detected", { timeout: 90000 });
  console.log("E2E_STEP_4_MIXED_REJECTED: OK");

  // 5. Restaurant analysis (unregistered restaurant flow in browser; registered flow verified in pytest)
  await page.goto(BASE + "/check/restaurant");
  await page.click('button[role="tab"]:has-text("not listed")');
  await page.fill('label:has-text("Restaurant name") input', "Corner Cafe");
  await page.fill('label:has-text("Dish name") input', "Pad Thai");
  await page.click('button:has-text("Check this dish")');
  await page.waitForSelector(".verdict", { timeout: 30000 });
  const restVerdict = await page.locator(".verdict h2").innerText();
  console.log("E2E_STEP_5_RESTAURANT:", restVerdict);

  // 6. Mobile viewport responsiveness check
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(BASE + "/history");
  await page.waitForLoadState("networkidle");
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth + 2,
  );
  console.log("E2E_STEP_6_MOBILE_OVERFLOW:", overflow);
  if (overflow) throw new Error("Horizontal overflow detected on mobile viewport");

  // 7. Logout (open TopBar user menu and trigger server-side token_version revocation)
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.click(".user-menu-trigger");
  await page.click('button:has-text("Sign out")');
  await page.waitForURL(/\/login/);
  console.log("E2E_STEP_7_LOGOUT: OK");

  await browser.close();
  if (errors.length) {
    console.error("E2E_CONSOLE_ERRORS:", errors);
    process.exit(1);
  }
  console.log("E2E_ALL_PASSED: 0 console/page errors");
})();
