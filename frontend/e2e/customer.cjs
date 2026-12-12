const assert = require("node:assert/strict");
const { chromium } = require("playwright-core");

async function run() {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(process.argv[2]);
    await page.getByRole("button", { name: "Create an account" }).click();
    await page.getByLabel("Username").fill("buyer");
    await page.getByLabel("Password").fill("Walkthrough-pass-42");
    await page.getByRole("button", { name: "Register and sign in" }).click();
    await page.getByRole("heading", { name: "Tech Talk" }).waitFor();
    await page.getByLabel("Venue", { exact: true }).fill("bandra");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("heading", { name: "Tech Talk" }).waitFor({ state: "hidden" });
    await page.getByLabel("Tickets", { exact: true }).fill("2");
    await page.getByRole("button", { name: "Book · ₹251.00" }).click();
    await page.getByText("Booked 2 tickets for Jazz Night. Total ₹251.00.").waitFor();
    assert.ok(await page.getByRole("button", { name: "Sold out" }).isDisabled());
    await page.getByRole("button", { name: "My Bookings" }).click();
    await page.getByText("Total ₹251.00", { exact: true }).waitFor();
    await page.getByRole("button", { name: "Cancel booking" }).click();
    await page.getByText("cancelled", { exact: true }).waitFor();
    assert.equal(await page.getByRole("button", { name: "Cancel booking" }).count(), 0);
    await page.getByRole("button", { name: "Events", exact: true }).click();
    const jazz = page.getByRole("article").filter({ hasText: "Jazz Night" });
    await jazz.getByText("2 seats available").waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.getByRole("button", { name: "Sign out" }).click();
    await page.getByLabel("Username").fill("buyer");
    await page.getByLabel("Password").fill("Walkthrough-pass-42");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.getByRole("button", { name: "My Bookings" }).click();
    await page.getByText("cancelled", { exact: true }).waitFor();
    assert.deepEqual(errors, []);
    console.log("PASS: registration, search, booking, sold-out inventory, cancellation and sign-in.");
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
