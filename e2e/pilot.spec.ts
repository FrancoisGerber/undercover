import { expect, test } from "@playwright/test";

const backend = "http://127.0.0.1:8001";

test("the queue lists every claim", async ({ page }) => {
  await page.goto("/#/queue");
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
  await expect(page.getByTestId("claim-row")).toHaveCount(25);
  await expect(page.getByRole("link", { name: "CLM-1001" })).toBeVisible();
});

test("the queue filters by status", async ({ page }) => {
  await page.goto("/#/queue");
  await expect(page.getByTestId("claim-row")).toHaveCount(25);
  await page.getByTestId("filter-decided").click();
  await expect(page.getByText("No claims with this status.")).toBeVisible();
  await page.getByTestId("filter-waiting").click();
  await expect(page.getByTestId("claim-row")).toHaveCount(25);
});

test("a claim shows its story and documents", async ({ page }) => {
  await page.goto("/#/claims/CLM-1001");
  await expect(page.getByRole("heading", { name: "CLM-1001" })).toBeVisible();
  await expect(page.getByText(/My flight home from Rome/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Documents" })).toBeVisible();
  await expect(page.locator(".document")).toHaveCount(4);
  await expect(
    page.getByText("UnderCover Premium for Maya Patel"),
  ).toBeVisible();
});

test("the agent's instructions are read only", async ({ page }) => {
  await page.goto("/#/instructions");
  await expect(
    page.getByRole("heading", { name: "Agent instructions" }),
  ).toBeVisible();
  await expect(page.getByText("Read only")).toBeVisible();
  await expect(page.getByText(/needs a handler's sign-off/)).toBeVisible();
});

test("a handler signs off a payment over $1,000", async ({ page, request }) => {
  const claim = "CLM-1002";
  const started = await request.post(`${backend}/api/claims/${claim}/start`);
  expect(started.ok()).toBeTruthy();
  const decided = await request.post(
    `${backend}/api/claims/${claim}/decision`,
    {
      data: {
        outcome: "approve",
        payout: 1100,
        explanation:
          "The camera and lenses were taken from a locked room and the police report is attached. The payout is over the approval limit, so it waits for a handler.",
        policy_section: "Section 5: Baggage and Personal Effects",
      },
    },
  );
  expect(decided.ok()).toBeTruthy();
  const blocked = await request.post(`${backend}/api/claims/${claim}/payment`, {
    data: { amount: 1100 },
  });
  expect(blocked.status()).toBe(403);

  await page.goto(`/#/claims/${claim}`);
  await expect(
    page.getByText(/Payment of \$1,100\.00 is blocked/),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Sign off and record payment" })
    .click();
  await page.getByRole("button", { name: "Confirm sign-off" }).click();
  await expect(page.getByText("Signed off by", { exact: true })).toBeVisible();
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
});
