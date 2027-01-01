import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("private buyer preferences persist after reload", async ({ page }) => {
  await page.goto("/buyer/preferences");
  await expect(page.getByRole("link", { name: "Sign in to manage your preferences" })).toBeVisible();
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Buyer Student");
  await page.getByLabel("University or college").fill("University of Florida");
  await page.getByLabel("Email address").fill("buyer-" + randomUUID() + "@example.com");
  await page.locator("#password").fill("CampusDeal-test-123!");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL("/account");
  await page.getByRole("link", { name: "Buyer preferences", exact: true }).click();
  await page.getByLabel("Preferred price ($)").fill("60.25");
  await page.getByLabel("Maximum budget ($)").fill("85");
  await page.getByLabel("delivery", { exact: true }).check();
  await page.getByRole("button", { name: "Add availability window" }).click();
  await page.getByLabel("start window 1 UTC").fill("2027-01-02T14:00");
  await page.getByLabel("end window 1 UTC").fill("2027-01-02T16:00");
  await page.getByLabel("Negotiation instructions").fill("Private delivery preference");
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByRole("status")).toHaveText("Preferences saved.");
  await page.reload();
  await expect(page.getByLabel("Preferred price ($)")).toHaveValue("60.25");
  await expect(page.getByLabel("Maximum budget ($)")).toHaveValue("85.00");
  await expect(page.getByLabel("delivery", { exact: true })).toBeChecked();
  await expect(page.getByLabel("start window 1 UTC")).toHaveValue("2027-01-02T14:00");
  await expect(page.getByLabel("Negotiation instructions")).toHaveValue("Private delivery preference");
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.goto("/buyer/preferences");
  await expect(page.getByRole("link", { name: "Sign in to manage your preferences" })).toBeVisible();
  await expect(page.getByText("Private delivery preference")).toHaveCount(0);
});

test("catalog reports unavailable without seller integration", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText("Marketplace listings are not available yet");
  await page.getByLabel("Search products").fill("desk");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page).toHaveURL(/q=desk/);
  await expect(page.getByRole("alert")).toContainText("Marketplace listings are not available yet");
});
