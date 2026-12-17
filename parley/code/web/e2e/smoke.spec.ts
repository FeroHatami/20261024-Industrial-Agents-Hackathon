import { expect, test, type Page } from "@playwright/test";

const SHOTS = "../../night/screens";

// let the bubble-in animations settle so the screenshots look like the real thing
async function shot(page: Page, name: string) {
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${SHOTS}/${name}` });
}

test("cockpit smoke: start P01 at L3, watch it run, open card + details, ask the copilot", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));

  await page.goto("/");
  await expect(page.getByText("Parley").first()).toBeVisible();
  await expect(page.locator('main[data-connected="true"]')).toBeVisible(); // the SSE stream is open
  await shot(page, "01-empty.png");

  // start P01 at L3
  await page.getByRole("button", { name: "New negotiation" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByRole("combobox").first().selectOption({ index: 0 }); // P01 is the first built case
  await page.getByRole("combobox").last().selectOption("L3");
  await shot(page, "02-new-negotiation.png");
  await page.getByRole("dialog").getByRole("button", { name: "Start negotiation", exact: true }).click();

  // bubbles appear live
  await expect(page.getByTestId("email-in").first()).toBeVisible({ timeout: 30_000 });
  await shot(page, "03-first-bubbles.png");
  await expect(page.getByTestId("email-out").first()).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("approval-card")).toBeVisible({ timeout: 60_000 });
  await shot(page, "04-approval.png");

  // click a term-sheet card -> side sheet
  await page.getByTestId("term-sheet-card").first().click();
  await expect(page.getByLabel("Detail sheet")).toBeVisible();
  await shot(page, "05-term-sheet-sheet.png");
  await page.getByLabel("Close", { exact: true }).first().click();

  // details pane
  await expect(page.getByLabel("Details", { exact: true })).toBeVisible();
  await expect(page.getByTestId("dossier-tags")).toContainText("naive costing");
  await shot(page, "06-details.png");

  // approve and see the deal close
  await page.getByRole("button", { name: "Approve" }).first().click();
  await expect(page.getByText(/approved/i).first()).toBeVisible({ timeout: 15_000 });
  await shot(page, "07-approved.png");

  // copilot
  await page.getByRole("button", { name: /Buyer Copilot/ }).click();
  await page.getByLabel("Message the copilot").fill("why did you offer that?");
  await page.getByLabel("Send").click();
  await expect(page.getByTestId("copilot-reply").first()).toContainText(/offered|because/i, { timeout: 15_000 });
  await shot(page, "08-copilot.png");

  // other views
  await page.getByRole("button", { name: /Benchmark/ }).click();
  if (!(await page.getByTestId("bench-table").isVisible())) await page.getByRole("button", { name: /Run again/ }).click();
  await expect(page.getByTestId("bench-table")).toBeVisible({ timeout: 60_000 });
  await shot(page, "09-bench.png");
  await page.getByRole("button", { name: /Settings/ }).click();
  await expect(page.getByText("Autonomy level")).toBeVisible();
  await shot(page, "10-settings.png");

  expect(errors, errors.join("\n")).toEqual([]);
});

test("RFQ with three bidders, agents log, approvals inbox and replay", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto("/");
  await page.getByRole("complementary").getByRole("button", { name: "New negotiation" }).click();
  await page.getByRole("combobox").first().selectOption({ label: /P05/ as never }).catch(() => {});
  const opts = await page.getByRole("combobox").first().locator("option").allTextContents();
  const idx = opts.findIndex((o) => o.includes("P05"));
  await page.getByRole("combobox").first().selectOption({ index: idx });
  await page.getByRole("combobox").last().selectOption("L2");
  await page.getByRole("dialog").getByRole("button", { name: "Start negotiation", exact: true }).click();
  await expect.poll(() => page.getByTestId("thread-row").count(), { timeout: 30_000 }).toBeGreaterThanOrEqual(3); // 3 RFQ bidders (+ P01 from the first test)
  await expect(page.getByTestId("email-in").first()).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("approval-card")).toBeVisible({ timeout: 60_000 });
  await shot(page, "11-rfq-three-bidders.png");

  await page.getByRole("button", { name: /Analyst Reads/ }).click();
  await expect(page.getByTestId("reasoning").first()).toBeVisible();
  await shot(page, "12-analyst-log.png");

  await page.getByRole("button", { name: /Approvals Moves/ }).click();
  await expect(page.getByTestId("approval-row").first()).toBeVisible();
  await shot(page, "13-approvals.png");

  await page.getByTestId("thread-row").first().click();
  await page.getByRole("link", { name: /Replay this run/ }).click();
  await page.getByRole("button", { name: /Play/ }).click();
  await expect(page.getByText(/dossier ready/i).first()).toBeVisible({ timeout: 15_000 });
  await shot(page, "14-replay.png");
  expect(errors, errors.join("\n")).toEqual([]);
});
