import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test("loads the APEX HUD shell", async ({ page }) => {
  await expect(page.getByTestId("app-shell")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Mission Brief" })).toBeVisible();
  await expect(page.getByText("health green")).toBeVisible();
});

test("renders the attack path route map", async ({ page }) => {
  await page.getByRole("button", { name: "Attack Graph" }).click();
  await expect(page.getByTestId("attack-graph")).toBeVisible();
  await expect(page.locator('[data-testid="attack-graph"] svg').first()).toBeVisible();
  await expect(page.getByLabel("Attack Graph", { exact: true }).getByText("pa-1 · execute")).toBeVisible();
  await expect(page.getByText("Validated route")).toBeVisible();
});

test("plays the timeline replay", async ({ page }) => {
  await page.getByRole("button", { name: "Timeline Replay" }).click();
  await expect(page.getByTestId("timeline-replay")).toBeVisible();
  await page.getByTestId("timeline-play").click();
  await expect(page.getByText("Event 2 of")).toBeVisible();
});

test("updates the control optimizer residual view", async ({ page }) => {
  await page.getByRole("button", { name: "Control Optimizer" }).click();
  await expect(page.getByTestId("control-optimizer")).toBeVisible();
  await expect(page.getByText("Patch web01 diagnostics")).toBeVisible();
  await page.getByTestId("optimizer-toggle").click();
  await expect(page.getByText("Residual risk")).toBeVisible();
  await expect(page.getByText("from", { exact: false })).toBeVisible();
});

test("shows instructor RBAC hint visibility state", async ({ page }) => {
  await page.getByRole("button", { name: "Instructor Console" }).click();
  await expect(page.getByTestId("instructor-rbac-hint")).toContainText("hidden for student roles");
  await expect(page.getByRole("button", { name: "Reveal tiered hint" })).toHaveCount(0);
  await page.getByLabel("Role").selectOption("instructor");
  await expect(page.getByTestId("instructor-rbac-hint")).toContainText("visible for instructor and admin roles");
  await expect(page.getByRole("button", { name: "Reveal tiered hint" })).toBeVisible();
});

test("renders the Arena big-screen", async ({ page }) => {
  await page.getByRole("button", { name: "Arena" }).click();
  await expect(page.getByTestId("arena-screen")).toBeVisible();
  await expect(page.getByTestId("arena-screen").getByText("Team Atlas").first()).toBeVisible();
  await expect(page.locator('[data-testid="arena-screen"] svg').first()).toBeVisible();
});

test("renders and advances the teleprompter", async ({ page }) => {
  await page.getByRole("button", { name: "Teleprompter" }).click();
  await expect(page.getByTestId("teleprompter-screen")).toBeVisible();
  await expect(page.getByText("Speaking script")).toBeVisible();
  await page.getByRole("button", { name: "Advance" }).click();
  await expect(page.getByTestId("teleprompter-screen").getByText("02")).toBeVisible();
});
