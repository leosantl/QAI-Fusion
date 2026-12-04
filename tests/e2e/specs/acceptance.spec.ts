import path from "node:path";
import { expect, test } from "@playwright/test";

/**
 * Automated version of the acceptance flow described in the master spec and
 * ROADMAP.md: login → create project → import dataset → run classical
 * algorithm → create circuit → run simulation → run hybrid experiment →
 * compare results → check history.
 *
 * Report export is NOT exercised here: it does not exist yet (see
 * PROJECT_STATUS.md, "Benchmarks e relatórios" — PENDENTE).
 *
 * Runs against real services: the API (SQLite-free, real PostgreSQL) and a
 * real Next.js dev server, both started by playwright.config.ts. No mocked
 * data anywhere — every assertion below is about data actually returned by
 * the backend engines (scikit-learn, Qiskit Aer, the quantum kernel, QAOA).
 */

const CSV_FIXTURE = path.resolve(__dirname, "../fixtures/sample_dataset.csv");

function uniqueSuffix() {
  return `${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
}

test.describe.configure({ mode: "serial" });

test("full acceptance flow: register → project → dataset → AI → quantum → hybrid → history", async ({
  page,
}) => {
  const suffix = uniqueSuffix();
  const email = `e2e-${suffix}@example.com`;
  const password = "e2e-password-123";
  const orgName = `E2E Org ${suffix}`;
  const fullName = "E2E Test User";
  const projectName = `E2E Project ${suffix}`;
  const datasetName = `e2e-dataset-${suffix}`;

  // ---- 1. Register (creates the org + first user, auto-logs-in) ----
  await page.goto("/register");
  await page.fill("#organization_name", orgName);
  await page.fill("#full_name", fullName);
  await page.fill("#email", email);
  await page.fill("#password", password);
  await page.click('button[type="submit"]');
  await expect(page).toHaveURL(/\/dashboard$/);

  // ---- 1b. Log out and log back in, to exercise the real login flow ----
  await page.click('button:has-text("Sair")');
  await expect(page).toHaveURL(/\/login$/);
  await page.fill("#email", email);
  await page.fill("#password", password);
  await page.click('button[type="submit"]');
  await expect(page).toHaveURL(/\/dashboard$/);

  // ---- 2. Create project ----
  await page.fill("#project_name", projectName);
  await page.click('button:has-text("Criar projeto")');
  const projectLink = page.locator("li", { hasText: projectName }).getByText("Abrir →");
  await expect(projectLink).toBeVisible();
  await projectLink.click();
  await expect(page).toHaveURL(/\/projects\/[0-9a-f-]+$/);
  const projectUrl = page.url();
  const projectId = projectUrl.split("/projects/")[1];
  expect(projectId).toMatch(/^[0-9a-f-]+$/);

  // ---- 3. Import dataset (real CSV upload + validation) ----
  await page.fill("#dataset_name", datasetName);
  await page.setInputFiles("#dataset_file", CSV_FIXTURE);
  await page.click('button:has-text("Enviar")');
  await expect(page.locator("li", { hasText: datasetName })).toContainText("válido");

  // ---- 4. AI Lab: run a classical algorithm ----
  await page.goto(`/projects/${projectId}/ai`);
  await page.selectOption("#dataset_id", { label: datasetName });
  // index 3 = random_forest (classification) — the fixture's "label" column
  // is binary, and random_forest reports an "accuracy" metric.
  await page.selectOption("#algorithm_name", { index: 3 });
  await page.fill("#target_column", "label");
  await page.click('button:has-text("Treinar")');
  const aiResultSection = page.locator("section", { hasText: "Resultado" }).last();
  await expect(aiResultSection.getByText(/^Status:/)).toBeVisible({ timeout: 30_000 });
  await expect(aiResultSection.locator("pre")).toContainText("accuracy");

  // History: the run just made must show up in "Execuções anteriores".
  await expect(page.locator("table")).toContainText("COMPLETED");

  // ---- 5. Quantum Lab: build and execute a real circuit (Qiskit Aer) ----
  await page.goto(`/projects/${projectId}/quantum`);
  await page.selectOption("#template", "bell");
  await page.fill("#shots", "1024");
  await page.click('button:has-text("Construir e executar")');
  await expect(page.getByText(/status completed/i)).toBeVisible({ timeout: 30_000 });

  // A Bell state must show (close to) only the 00 and 11 outcomes.
  const countsSection = page.locator("section", { hasText: "Resultado" }).last();
  await expect(countsSection.locator("span.font-mono")).toHaveCount(2);
  const bitstrings = await countsSection.locator("span.font-mono").allTextContents();
  expect(new Set(bitstrings)).toEqual(new Set(["00", "11"]));

  // ---- 6. Hybrid Lab: run a hybrid experiment and compare results ----
  await page.goto(`/projects/${projectId}/hybrid`);
  await page.selectOption("#hybrid_dataset_id", { label: datasetName });
  await page.selectOption("#hybrid_mode", "hybrid");
  await page.selectOption("#hybrid_algorithm_name", { index: 3 }); // random_forest
  await page.fill("#hybrid_target_column", "label");
  await page.click('button:has-text("Executar")');

  await expect(page.getByText(/Resultado — modo hybrid/)).toBeVisible({ timeout: 60_000 });
  // Hybrid mode must combine at least one classical and one quantum run
  // under a single experiment, with an explicit no-advantage-claim note.
  const hybridResultSection = page.locator("section", { hasText: "Resultado — modo" });
  const runRows = hybridResultSection.locator("table tbody tr");
  await expect(runRows).toHaveCount(2);
  await expect(hybridResultSection.locator("pre")).toContainText("não implica vantagem geral");

  // ---- 7. Check history again: the dataset list and AI runs persisted ----
  await page.goto(`/projects/${projectId}`);
  await expect(page.locator("li", { hasText: datasetName })).toBeVisible();
  await page.goto(`/projects/${projectId}/ai`);
  await expect(page.locator("table tbody tr").first()).toBeVisible();
});
