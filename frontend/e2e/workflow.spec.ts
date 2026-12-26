import { test, expect, type Page } from "@playwright/test";

async function createTicket(page: Page, mode = "assisted", clue = false) {
  await page.getByRole("button", { name: "New ticket", exact: true }).click();
  await page
    .getByLabel("Ticket title", { exact: true })
    .fill("VPN private sites unreachable");
  await page
    .getByLabel("Description and symptoms")
    .fill(
      clue
        ? "Private sites are unreachable. The profile still lists the previous gateway. VPN-201."
        : "Private sites are unreachable. VPN-201. The cause is not confirmed.",
    );
  await page.getByLabel("Application", { exact: true }).fill("Corporate Workspace");
  await page.getByLabel("Application version", { exact: true }).fill("5.2");
  await page.getByLabel("Environment", { exact: true }).selectOption("prod");
  await page.getByLabel("Business impact").selectOption("high");
  await page.getByLabel("Urgency", { exact: true }).selectOption("medium");
  await page.getByLabel("Handling mode").selectOption(mode);
  await page
    .getByRole("button", { name: "Create ticket", exact: true })
    .click();
  await expect(
    page.getByRole("heading", {
      name: "VPN private sites unreachable",
      exact: true,
    }),
  ).toBeVisible();
}

test("home stays available with a saved session and opens the same ticket queue", async ({
  page,
}) => {
  await page.goto("/workspace/");
  await page.getByRole("link", { name: "Go to home" }).click();
  await expect(page).toHaveURL((url) => url.pathname === "/");
  const homeHeading = page.getByRole("heading", {
    name: "Investigate support tickets",
  });
  await expect(homeHeading).toBeVisible();

  await page.getByRole("button", { name: "Start demo session" }).click();
  await expect(page).toHaveURL(/\/workspace\/$/);
  await createTicket(page, "manual");

  await page.getByRole("link", { name: "Relay Home" }).locator("svg").click();
  await expect(page).toHaveURL((url) => url.pathname === "/");
  await page.reload();
  await expect(homeHeading).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Ticket workspace" }),
  ).toHaveCount(0);
  await page.getByRole("link", { name: "Continue to workspace" }).click();
  await expect(page).toHaveURL(/\/workspace\/$/);
  await expect(
    page.getByText("VPN private sites unreachable", { exact: true }),
  ).toBeVisible();
});

test("assisted workflow: clarify, cite, give feedback, export, resolve and reopen", async ({
  page,
}) => {
  const consoleErrors: string[] = [];
  page.on("pageerror", (error) => consoleErrors.push(error.message));
  await page.goto("/");
  await page.getByRole("button", { name: "Start demo session" }).click();
  await expect(page).toHaveURL(/\/workspace\/$/);
  await createTicket(page);
  await page
    .getByRole("button", { name: "Analyze ticket", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Confirm the diagnostic clues" }),
  ).toBeVisible();
  await page.getByLabel("KB0001-W1:", { exact: false }).selectOption("yes");
  await page.getByRole("button", { name: "Analyze with answers" }).click();
  await expect(
    page
      .getByRole("heading", {
        name: "Import the approved gateway profile",
        exact: true,
      })
      .first(),
  ).toBeVisible();
  await expect(
    page.getByText("2. Import the approved gateway profile.", { exact: true }),
  ).toHaveCount(0);
  await expect(
    page
      .getByText("Import the approved gateway profile.", { exact: true })
      .first(),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Useful", exact: true })
    .first()
    .click();
  await expect(
    page.getByText("Feedback saved. Ticket resolution status is unchanged."),
  ).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export audit" }).click();
  expect((await download).suggestedFilename()).toMatch(/^audit-.*\.json$/);
  await page
    .getByLabel("Verification notes")
    .fill(
      "Confirmed a synthetic connection can reach the private test service.",
    );
  const simulatedOutcome = page.getByRole("checkbox", {
    name: "This is a simulated outcome",
  });
  await expect(simulatedOutcome).toBeChecked();
  await simulatedOutcome.press("Space");
  await expect(simulatedOutcome).not.toBeChecked();
  await simulatedOutcome.press("Space");
  await expect(simulatedOutcome).toBeChecked();
  await page.getByRole("button", { name: "Mark verified resolution" }).click();
  await expect(
    page.getByRole("button", { name: "Reopen ticket", exact: true }),
  ).toBeVisible();
  await page
    .getByLabel("Reason for reopening")
    .fill("The synthetic test symptom returned on the next check.");
  await page
    .getByRole("button", { name: "Reopen ticket", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Mark verified resolution" }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Resolution metrics", exact: true })
    .click();
  await expect(
    page
      .getByRole("row", { name: /^AI assisted/ })
      .getByText("0", { exact: true }),
  ).toBeVisible();
  await page.screenshot({
    path: "test-results/metrics-desktop.png",
    fullPage: true,
  });
  expect(consoleErrors).toEqual([]);
});

test("manual workflow and mobile layout support knowledge search without analysis", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Start demo session" }).click();
  await createTicket(page, "manual");
  await expect(
    page.getByRole("button", { name: "Analyze ticket", exact: true }),
  ).toHaveCount(0);
  await page
    .getByRole("button", { name: "Knowledge search", exact: true })
    .click();
  await page
    .getByLabel("Search symptoms or error code")
    .fill("private sites previous gateway");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(
    page
      .getByRole("heading", {
        name: "Import the approved gateway profile",
        exact: true,
      })
      .first(),
  ).toBeVisible();
  const fits = await page.evaluate(
    () => document.documentElement.scrollWidth <= window.innerWidth,
  );
  expect(fits).toBe(true);
  await page.screenshot({
    path: "test-results/search-mobile.png",
    fullPage: true,
  });
});

test("classification review preserves the prediction and persists an analyst correction", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start demo session" }).click();
  await createTicket(page);
  await page
    .getByRole("button", { name: "Analyze ticket", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Review classification", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("uncalibrated local probability", { exact: true }),
  ).toBeVisible();
  await page
    .getByLabel("Classification decision", { exact: true })
    .selectOption("corrected");
  await page
    .getByLabel("Correct category and subcategory")
    .selectOption("Network/Wireless");
  await page
    .getByLabel("Classification review note")
    .fill("Analyst verified the wireless connection is the affected service.");
  await page
    .getByRole("button", { name: "Save classification review" })
    .click();
  await expect(
    page.getByText("Classification review saved.", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Latest analyst decision: corrected"),
  ).toBeVisible();
  await expect(
    page.getByRole("paragraph").filter({ hasText: /^Network \/ Wireless$/ }),
  ).toBeVisible();
  await expect(page.getByText("VPN", { exact: true }).first()).toBeVisible();
  const auditPromise = page.waitForResponse((r) => r.url().endsWith("/audit"));
  await page.getByRole("button", { name: "Export audit" }).click();
  const audit = await (await auditPromise).json();
  expect(audit.analysis.classification.subcategory).toBe("VPN");
  expect(
    audit.feedback.find(
      (f: { decision?: string }) => f.decision === "corrected",
    ).confirmed_classification.subcategory,
  ).toBe("Wireless");
  expect(audit.ticket.resolved_at).toBeNull();
  await page.reload();
  await page
    .getByRole("button", {
      name: "VPN private sites unreachable",
      exact: false,
    })
    .first()
    .click();
  await expect(
    page.getByText("Latest analyst decision: corrected"),
  ).toBeVisible();
  await page.screenshot({
    path: "test-results/classification-review-desktop.png",
    fullPage: true,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: "test-results/classification-review-mobile.png",
    fullPage: true,
  });
});

test("BoardUI queue filters tickets and opens a result from the keyboard", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Start demo session" }).click();
  await createTicket(page, "manual");
  await page.getByRole("button", { name: "Show full queue" }).click();

  const queue = page.getByRole("region", { name: "Ticket queue" });
  await expect(queue.getByRole("heading")).toBeFocused();
  await queue.getByRole("radio", { name: "Resolved", exact: true }).click();
  await expect(queue.getByText("No tickets match your filters.")).toBeVisible();
  await queue.getByRole("radio", { name: "Open", exact: true }).click();

  const search = queue.getByRole("searchbox", { name: "Search tickets" });
  await search.fill("no match");
  await expect(queue.getByText("No tickets match your filters.")).toBeVisible();
  await search.fill("VPN-201");
  const ticket = queue.getByRole("button", {
    name: /VPN private sites unreachable/,
  });
  await expect(ticket).toBeVisible();
  await ticket.focus();
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("heading", {
      name: "VPN private sites unreachable",
      exact: true,
    }),
  ).toBeFocused();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("BoardUI cohort switch cannot display the previous cohort's delayed response", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start demo session" }).click();

  let release!: () => void;
  const pending = new Promise<void>((resolve) => {
    release = resolve;
  });
  let finished!: () => void;
  const lateResponse = new Promise<void>((resolve) => {
    finished = resolve;
  });
  await page.route(
    /\/api\/v1\/metrics\?simulated=(true|false)$/,
    async (route) => {
      const simulated = route.request().url().endsWith("true");
      if (simulated) await pending;
      try {
        const totals = {
          total: 10,
          resolved: simulated ? 9 : 2,
          mttr_seconds: 80,
        };
        await route.fulfill({
          headers: { "access-control-allow-origin": "*" },
          json: {
            cohorts: { manual: totals, assisted: totals },
            simulated,
            improvement_percent: 0,
            notice: "Demo outcomes",
          },
        });
      } catch (error) {
        if (!simulated) throw error;
      } finally {
        if (simulated) finished();
      }
    },
  );

  const first = page.waitForRequest(
    (request) =>
      request.method() === "GET" &&
      request.url().endsWith("/metrics?simulated=true"),
    { timeout: 8000 },
  );
  const manual = page.getByRole("row", { name: /^Manual/ });
  try {
    await page
      .getByRole("button", { name: "Resolution metrics", exact: true })
      .click();
    await first;
    await page.getByRole("radio", { name: "Observed", exact: true }).click();
    await expect(manual.getByText("2", { exact: true })).toBeVisible();
  } finally {
    release();
  }
  await lateResponse;
  await expect(manual.getByText("2", { exact: true })).toBeVisible();
  await expect(manual.getByText("9", { exact: true })).toHaveCount(0);
});

test("creates a ticket with just the two visible required fields", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Start demo session" }).click();
  await page.getByRole("button", { name: "New ticket", exact: true }).click();

  await expect(
    page.getByRole("heading", { level: 1, name: "New ticket" }),
  ).toBeFocused();
  const form = page.getByRole("form", { name: "New ticket" });
  const title = form.getByLabel("Ticket title", { exact: true });
  const description = form.getByLabel("Description and symptoms");
  const submit = form.getByRole("button", { name: "Create ticket" });
  await expect(title).toBeEmpty();
  await expect(description).toBeEmpty();
  await expect(
    form
      .getByRole("group", { name: "Optional details" })
      .getByLabel("Application", { exact: true }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);

  await submit.click();
  await expect(title).toBeFocused();
  await title.fill("Synthetic printer is offline");
  await submit.click();
  await expect(description).toBeFocused();
  await description.fill(
    "The test printer stopped accepting print jobs after sign-in.",
  );
  await submit.click();
  await expect(
    page.getByRole("heading", {
      name: "Synthetic printer is offline",
      exact: true,
    }),
  ).toBeFocused();
});
