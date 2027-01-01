import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAGUlEQVR4nGMUjItkIAUwkaR6VMOohiGlAQCW1gDoP8VB3gAAAABJRU5ErkJggg==", "base64");

test("seller creates, uploads, updates and deletes a listing", async ({ page }) => {
  await page.goto("/sell");
  await expect(page).toHaveURL("/login");
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Seller Student");
  await page.getByLabel("University or college").fill("University of Florida");
  await page.getByLabel("Email address").fill("seller-" + randomUUID() + "@example.com");
  await page.locator("#password").fill("CampusDeal-test-123!");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL("/account");

  await page.getByRole("link", { name: "Sell", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Sell a product" })).toBeVisible();
  await page.getByLabel("Product title").fill("Study desk");
  await page.getByLabel("Description").fill("Wooden desk in good condition");
  await page.getByLabel("Asking price ($)", { exact: true }).fill("80.50");
  await page.getByLabel("Minimum acceptable price ($)", { exact: true }).fill("65.25");
  await page.getByLabel("Negotiation instructions").fill("Prefer pickup on Saturday");
  await page.getByRole("button", { name: "Add availability" }).click();
  await page.getByLabel("Start 1").fill("2027-01-03T10:00");
  await page.getByLabel("End 1").fill("2027-01-03T12:00");
  await page.getByRole("button", { name: "Create listing & add photos" }).click();
  await expect(page).toHaveURL(/\/my-listings\/[\w-]+\/edit$/);
  await expect(page.getByRole("heading", { name: "Edit listing" })).toBeVisible();

  await page.getByLabel("Choose a photo").setInputFiles({
    name: "desk-test.png", mimeType: "image/png", buffer: png,
  });
  await expect(page.getByAltText("Selected photo preview")).toBeVisible();
  await page.getByRole("button", { name: "Upload photo" }).click();
  const image = page.getByAltText("Product photo 1", { exact: true });
  await expect(image).toBeVisible();
  await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);
  const photoUrl = await image.getAttribute("src");
  expect((await page.request.get(photoUrl!)).status()).toBe(200);

  await page.getByLabel("Product title").fill("Updated desk");
  await page.getByLabel("Asking price ($)", { exact: true }).fill("75.00");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toHaveText("Listing saved.");
  await page.reload();
  await expect(page.getByLabel("Product title")).toHaveValue("Updated desk");
  await expect(page.getByLabel("Minimum acceptable price ($)", { exact: true })).toHaveValue("65.25");
  await expect(page.getByLabel("Start 1")).toHaveValue("2027-01-03T10:00");
  await page.getByRole("button", { name: "Remove photo 1" }).click();
  await expect(page.getByText("0 of 5 photos", { exact: false })).toBeVisible();
  expect((await page.request.get(photoUrl!)).status()).toBe(404);

  await page.getByRole("link", { name: "My listings", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Updated desk" })).toBeVisible();
  await expect(page.getByText("$75.00", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await page.getByRole("button", { name: "Confirm delete" }).click();
  await expect(page.getByRole("heading", { name: "Nothing listed yet" })).toBeVisible();
});
