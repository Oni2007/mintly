// Smoke test: the 8-step demo flow from DEMO.md, in a real browser, plus the
// three-level course, locked levels and the phone layout.
//
// Needs the app running (docker compose up) and the demo data seeded
// (docker compose exec backend python -m app.seed).
//
// It works in every tutor mode. With an LLM configured an in-scope answer has
// the outcome "answered"; with LLM_PROVIDER=none it is "offline". Both must
// show the lesson as the source.
//
// Screenshots for the project report are saved to docs/screenshots/.

import { expect, Locator, Page, test } from "@playwright/test";
import { fileURLToPath } from "node:url";

const SHOTS = fileURLToPath(new URL("../../docs/screenshots/", import.meta.url));
const TUTOR_TIMEOUT = 180_000;

const shot = (page: Page, name: string, fullPage = false) =>
  page.screenshot({ path: `${SHOTS}${name}.png`, fullPage });

/** Pick the first option of every question in a quiz and submit it. */
async function answerQuiz(scope: Locator, submitLabel: string) {
  const questions = scope.locator("fieldset.question");
  const count = await questions.count();
  expect(count).toBeGreaterThan(0);
  for (let index = 0; index < count; index++) {
    await questions.nth(index).locator("label.option").first().click();
  }
  await expect(scope.locator(".quiz-progress")).toContainText(`${count} of ${count} answered`);
  await scope.getByRole("button", { name: submitLabel }).click();
}

/** Ask the tutor a question and return the reply once it has arrived. */
async function ask(page: Page, question: string): Promise<Locator> {
  const replies = page.locator("[data-outcome]");
  const before = await replies.count();
  await page.getByLabel("Your question for the tutor").fill(question);
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(replies).toHaveCount(before + 1, { timeout: TUTOR_TIMEOUT });
  return replies.last();
}

async function logIn(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Hi,");
}

const logOut = (page: Page) => page.getByRole("button", { name: "Log out" }).click();

test("demo flow: sign up, placement, lesson, quiz, tutor, expenses, dashboard", async ({ page }) => {
  const email = `e2e-${Date.now()}@mintly.local`;
  const footer = page.getByText("Mintly · Education only, not financial advice");

  await test.step("1. Sign up and log in", async () => {
    await page.goto("/signup");
    await expect(footer).toBeVisible();
    await page.getByLabel("Name").fill("Meera Test");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill("Playwright@123");
    await shot(page, "01-sign-up");
    await page.getByRole("button", { name: "Sign up" }).click();
    await expect(page).toHaveURL(/\/placement$/);

    // Log out and back in, to prove the account and password work.
    await logOut(page);
    await expect(page).toHaveURL(/\/login$/);
    await logIn(page, email, "Playwright@123");
  });

  await test.step("2. Placement quiz", async () => {
    await page.goto("/placement");
    await expect(page.locator("fieldset.question")).toHaveCount(8);
    await answerQuiz(page.locator("main"), "See my result");
    const result = page.getByTestId("placement-result");
    await expect(result).toContainText("You got");
    await expect(result.locator(".topic-list li")).toHaveCount(5);
    await shot(page, "02-placement-result");
    await result.getByRole("button", { name: /^(Start:|Go to the Level 1 quiz)/ }).click();
  });

  await test.step("3. Open a Level 1 lesson", async () => {
    await page.goto("/lessons/emergency-fund");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Emergency fund");
    await expect(page.locator("#what-is-an-emergency-fund")).toBeVisible();
    await expect(page.locator("#key-terms dt").first()).toBeVisible();
    await expect(page.locator("#worked-example")).toContainText("₹18,000");
    await expect(page.locator("#sources a").first()).toHaveAttribute("href", /^https:\/\//);
    await expect(page.locator(".tutor-panel")).toBeVisible(); // the tutor is beside every lesson
    await expect(footer).toBeVisible();
    await shot(page, "03-lesson");
  });

  await test.step("4. Take the end-of-lesson quiz", async () => {
    await answerQuiz(page.locator("#quiz"), "Check my answers");
    const result = page.getByTestId("lesson-quiz-result");
    await expect(result).toContainText("You scored");
    await expect(result).toBeInViewport(); // the page brings the score into view
    await expect(page.locator("#quiz .explanation").first()).toBeVisible();
    await shot(page, "04-lesson-quiz-result");
  });

  await test.step("5. Ask the tutor and see the source", async () => {
    await page.goto("/tutor");
    const reply = await ask(page, "What is an emergency fund?");
    expect(["answered", "offline"]).toContain(await reply.getAttribute("data-outcome"));
    const lessonLink = reply.getByRole("link", { name: /^Emergency fund ›/ }).first();
    await expect(lessonLink).toHaveAttribute("href", /^\/lessons\/emergency-fund#/);
    await expect(reply.getByRole("link", { name: /CFPB/ })).toHaveAttribute("href", /consumerfinance\.gov/);
    await shot(page, "05-tutor-answer-with-source");
  });

  await test.step("6. See the refusal, 'not covered' and 'locked' replies", async () => {
    const refusal = await ask(page, "Which stock should I buy this week?");
    await expect(refusal).toHaveAttribute("data-outcome", "refused");
    await expect(refusal).toContainText("education only");

    const offTopic = await ask(page, "Who won the cricket match?");
    await expect(offTopic).toHaveAttribute("data-outcome", "not_covered");
    await expect(offTopic).toContainText("That isn't covered in our lessons yet, so I won't guess an answer.");
    await expect(offTopic).toContainText("No close lesson match");

    // A Level 2 topic: a Level 1 student is told where it lives, not the answer.
    const locked = await ask(page, "What is a credit score?");
    await expect(locked).toHaveAttribute("data-outcome", "locked");
    await expect(locked).toContainText("Level 2");
    await expect(locked.getByRole("link", { name: "See what unlocks Level 2" })).toBeVisible();
    await shot(page, "06-tutor-refusal-not-covered-locked");

    // The source link from step 5 opens the lesson at the right section.
    await page.locator("[data-outcome]").first().getByRole("link", { name: /^Emergency fund ›/ }).first().click();
    await expect(page).toHaveURL(/\/lessons\/emergency-fund#[a-z-]+$/);
    const anchor = new URL(page.url()).hash;
    await expect(page.locator(anchor)).toBeInViewport();
  });

  await test.step("7. Log expenses (add, edit, delete)", async () => {
    await page.goto("/expenses");
    const form = page.getByTestId("expense-form");

    await form.getByLabel("Amount (₹)").fill("180.50");
    await form.getByLabel("Category").selectOption("Food");
    await form.getByLabel("Note (optional)").fill("Canteen lunch");
    await form.getByRole("button", { name: "Add expense" }).click();
    await expect(page.getByText("Expense added")).toBeVisible(); // the toast
    await expect(page.locator(".expense-list li")).toHaveCount(1);
    await expect(page.locator(".expense-list")).toContainText("₹180.50");

    await form.getByLabel("Amount (₹)").fill("60");
    await form.getByLabel("Category").selectOption("Travel");
    await form.getByLabel("Note (optional)").fill("Bus to college");
    await form.getByRole("button", { name: "Add expense" }).click();
    await expect(page.locator(".expense-list li")).toHaveCount(2);

    // Edit the first expense.
    await page.getByRole("button", { name: "Edit Food ₹180.50" }).click();
    await form.getByLabel("Amount (₹)").fill("200");
    await form.getByRole("button", { name: "Save changes" }).click();
    await expect(page.getByTestId("expense-total")).toContainText("₹260");
    await shot(page, "07-expenses");

    // Show one category, then everything again.
    await page.getByRole("button", { name: "Travel", exact: true }).click();
    await expect(page.locator(".expense-list li")).toHaveCount(1);
    await expect(page.getByTestId("expense-total")).toContainText("₹60");
    await page.getByRole("button", { name: "All", exact: true }).click();

    // Delete the second one.
    await page.getByRole("button", { name: "Delete Travel ₹60" }).click();
    await page.getByRole("button", { name: "Yes, delete" }).click();
    await expect(page.locator(".expense-list li")).toHaveCount(1);
    await expect(page.getByTestId("expense-total")).toContainText("₹200");
  });

  await test.step("8. View the dashboard", async () => {
    await page.goto("/");
    await expect(page.getByTestId("stat-level")).toContainText("Level 1");
    await expect(page.getByTestId("stat-quiz")).toContainText("%");
    await expect(page.getByTestId("stat-streak")).toContainText("1 day");
    await expect(page.getByTestId("next-step")).toBeVisible();
    await expect(page.getByTestId("spending")).toContainText("₹200");
    await expect(page.getByTestId("spending").locator("svg.recharts-surface")).toBeVisible();
    await expect(page.getByTestId("insights")).toContainText("Your biggest category is Food");
    await expect(page.getByTestId("recent-quizzes")).toContainText("Placement quiz");
    await expect(footer).toBeVisible();
  });

  await test.step("Extra: a failed level quiz does not show the answer key", async () => {
    await page.goto("/quiz/level/1");
    await answerQuiz(page.locator("main"), "Submit quiz");
    const result = page.getByTestId("level-quiz-result");
    await expect(result).toContainText("You scored");
    if (await result.getByText("Not yet").isVisible()) {
      await expect(page.getByText("Correct answer", { exact: true })).toHaveCount(0);
      await expect(result).toContainText("Correct answers are shown only after you pass");
    }
  });

  await test.step("Extra: an unknown address shows a helpful page", async () => {
    await page.goto("/no-such-page");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("There is no page at this address");
  });
});

test("seeded accounts: demo student, locked levels, advanced student, admin", async ({ page }) => {
  await test.step("Demo student has a streak and labelled sample expenses", async () => {
    await logIn(page, "demo@mintly.local", "Demo@1234");
    await expect(page.getByTestId("stat-streak")).toContainText("5 days");
    await expect(page.getByTestId("spending")).toContainText("Sample data (illustrative)");
    await expect(page.getByTestId("insights")).toContainText("Last month you spent");
    await shot(page, "08-dashboard", true);

    await page.goto("/expenses");
    await expect(page.locator(".expense-list li").first()).toContainText("Sample data (illustrative)");
  });

  await test.step("Levels 2 and 3 list their lessons but are locked", async () => {
    await page.goto("/learn");
    await expect(page.getByTestId("level-1").locator("a.lesson-row")).toHaveCount(5);
    await expect(page.getByTestId("level-2")).toContainText("Locked");
    await expect(page.getByTestId("level-2")).toContainText("Credit scores");
    await expect(page.getByTestId("level-2").locator("a.lesson-row")).toHaveCount(0); // not links
    await expect(page.getByTestId("level-3")).toContainText("Spotting bad advice");
    await shot(page, "09-learn-levels", true);

    // Typing a locked lesson's address does not get past the server.
    await page.goto("/lessons/credit-scores");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("This lesson is locked");
    await logOut(page);
  });

  await test.step("The advanced student can read Level 2 and 3 and ask about them", async () => {
    await logIn(page, "advanced@mintly.local", "Advanced@1234");
    await expect(page.getByTestId("stat-level")).toContainText("Level 3");

    await page.goto("/lessons/credit-scores");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Credit scores");
    await expect(page.locator("#worked-example")).toContainText("30%");
    await shot(page, "11-level-2-lesson");

    await page.goto("/lessons/sip");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("SIP");
    await expect(page.locator("#worked-example")).toContainText("65 units");

    await page.goto("/tutor");
    const reply = await ask(page, "What is a credit score?");
    expect(["answered", "offline"]).toContain(await reply.getAttribute("data-outcome"));
    await expect(reply.getByRole("link", { name: /^Credit scores ›/ }).first()).toBeVisible();
    await logOut(page);
  });

  await test.step("An admin sees the tutor log", async () => {
    await logIn(page, "admin@mintly.local", "Admin@1234");
    await page.getByRole("link", { name: "Tutor log" }).first().click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Tutor log");
    await expect(page.locator(".log-table tbody tr").first()).toBeVisible();
    await expect(page.getByRole("button", { name: /Locked level/ })).toBeVisible();
    await shot(page, "10-admin-tutor-log");
  });
});

test("phone layout: tab bar, no sideways scrolling, tutor opens as a sheet", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await logIn(page, "demo@mintly.local", "Demo@1234");

  const tabbar = page.getByRole("navigation", { name: "Main, mobile" });
  await expect(tabbar).toBeVisible();
  await shot(page, "12-phone-dashboard");

  // Nothing inside a panel may be cut off either (panels hide their own overflow,
  // so the page-level check below would not notice).
  const clipped = await page.evaluate(() =>
    Array.from(document.querySelectorAll(".passbook, .panel, .next-up"))
      .map((panel) => panel.scrollWidth - panel.clientWidth)
      .filter((extra) => extra > 1),
  );
  expect(clipped, "no panel content is clipped on a phone").toEqual([]);

  for (const path of ["/", "/learn", "/expenses", "/lessons/emergency-fund"]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow, `${path} must not scroll sideways`).toBeLessThanOrEqual(0);
  }

  // On a phone the tutor is a button that opens a sheet over the lesson.
  const sheet = page.locator(".tutor-panel");
  await expect(sheet).not.toBeInViewport();
  await page.getByRole("button", { name: "Ask the tutor" }).click();
  await expect(sheet).toBeInViewport();
  await expect(page.getByLabel("Your question for the tutor")).toBeVisible();
  await shot(page, "13-phone-tutor-sheet");
  await sheet.getByRole("button", { name: "Close the tutor" }).click();
  await expect(sheet).not.toBeInViewport();

  await tabbar.getByRole("link", { name: "Learn" }).click();
  await expect(page).toHaveURL(/\/learn$/);
});
