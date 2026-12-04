import { expect, test, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const analystEmail =
  process.env.E2E_ANALYST_EMAIL ?? "analyst.e2e@municipaldata.invalid";
const viewerEmail =
  process.env.E2E_VIEWER_EMAIL ?? "viewer.e2e@municipaldata.invalid";
const adminEmail =
  process.env.E2E_ADMIN_EMAIL ?? "admin.e2e@municipaldata.invalid";
const analystPassword = process.env.E2E_ANALYST_PASSWORD;
const viewerPassword = process.env.E2E_VIEWER_PASSWORD;
const adminPassword = process.env.E2E_ADMIN_PASSWORD;
const runId = process.env.E2E_RUN_ID ?? Date.now().toString();
const agreementNumber = `E2E-CONV-${runId}`;
const transferNumber = `E2E-REP-${runId}`;

async function login(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Senha").fill(password);
  await page.getByRole("button", { name: /Entrar com segurança/i }).click();
  await expect(
    page.getByRole("heading", { name: /Visão executiva/i }),
  ).toBeVisible();
}

test.beforeAll(() => {
  if (!analystPassword || !viewerPassword || !adminPassword) {
    throw new Error("E2E analyst, viewer, and admin passwords are required.");
  }
});

test.describe.serial("MunicipalData full-stack journeys", () => {
  test("authenticates and exposes dashboard, municipality search, and reports", async ({
    page,
  }) => {
    await login(page, analystEmail, analystPassword!);
    await expect(page.getByText("Catálogo oficial IBGE")).toBeVisible();
    await expect(page.getByText("Evolução mensal de repasses")).toBeVisible();

    await page.getByRole("link", { name: "Municípios" }).click();
    await page.getByLabel("Pesquisar").fill("Florianópolis");
    await expect(
      page.getByRole("link", { name: "Florianópolis" }),
    ).toBeVisible();
    await page.getByRole("link", { name: "Florianópolis" }).click();
    await expect(page.getByText("Código IBGE 4205407")).toBeVisible();

    await page.getByRole("link", { name: "Relatórios" }).click();
    await expect(
      page.getByRole("heading", { name: "Relatórios financeiros" }),
    ).toBeVisible();
    await expect(
      page.getByText("Distribuição financeira por região"),
    ).toBeVisible();
  });

  test("creates an agreement and its transfer through the UI", async ({
    page,
  }) => {
    await login(page, analystEmail, analystPassword!);
    await page.getByRole("link", { name: "Convênios" }).click();
    await page.getByRole("button", { name: "Novo convênio" }).click();
    await page.getByLabel("Número").fill(agreementNumber);
    await page.getByLabel("Código IBGE").fill("4205407");
    await page.locator("#agreement-agency").selectOption({ index: 1 });
    await page.getByLabel("Valor previsto").fill("1000.00");
    await page.getByLabel("Valor conveniado").fill("1000.00");
    await page.getByLabel("Valor empenhado").fill("750.00");
    await page.getByLabel("Início").fill("2026-01-01");
    await page.getByLabel("Fim").fill("2026-12-31");
    await page
      .getByLabel("Objeto")
      .fill("[DADO SINTÉTICO] Jornada integrada Playwright");
    await page.getByRole("button", { name: "Cadastrar convênio" }).click();
    await expect(page.getByRole("dialog")).toBeHidden();
    await page.getByLabel("Pesquisar").fill(agreementNumber);
    await expect(
      page.getByRole("link", { name: agreementNumber }),
    ).toBeVisible();

    await page.getByRole("link", { name: "Repasses" }).click();
    await page.getByRole("button", { name: "Novo repasse" }).click();
    const agreementOption = page
      .locator("#transfer-agreement option")
      .filter({ hasText: agreementNumber });
    await expect(agreementOption).toHaveCount(1);
    await page
      .locator("#transfer-agreement")
      .selectOption((await agreementOption.getAttribute("value")) ?? "");
    await page.getByLabel("Número da parcela").fill(transferNumber);
    await page.locator("#transfer-status").selectOption("PAID");
    await page.getByLabel("Valor", { exact: true }).fill("250.25");
    await page.getByLabel("Data", { exact: true }).fill("2026-06-30");
    await page.getByLabel("Observação").fill("[DADO SINTÉTICO] Repasse E2E");
    await page.getByRole("button", { name: "Registrar repasse" }).click();
    await expect(page.getByRole("dialog")).toBeHidden();
    await expect(page.getByText(transferNumber)).toBeVisible();
  });

  test("processes valid, inconsistent, and idempotently repeated imports", async ({
    page,
  }) => {
    const validFileName = `valid-${runId}.csv`;
    const validCsv = [
      "Identificador Externo;Cód. IBGE;Nome do Município;Órgão;Nº Convênio;Objeto;Valor Total;Data Início;Data Fim;Situação",
      `E2E-${runId};4205407;Florianópolis;Órgão Demonstrativo A;E2E-IMP-${runId};[DADO SINTÉTICO] Importação E2E;1234,56;01/01/2026;31/12/2026;Ativo`,
    ].join("\n");
    await login(page, analystEmail, analystPassword!);
    await page.getByRole("link", { name: "Importações" }).click();

    const input = page.locator('input[type="file"]');
    await input.setInputFiles({
      name: validFileName,
      mimeType: "text/csv",
      buffer: Buffer.from(validCsv),
    });
    await page.getByRole("button", { name: "Processar arquivo" }).click();
    await expect(
      page.getByText("Arquivo processado e registrado com sucesso."),
    ).toBeVisible();
    await page.getByRole("link", { name: validFileName }).click();
    await expect(
      page.getByText("Pré-visualização dos registros válidos"),
    ).toBeVisible();
    await page.getByRole("button", { name: "Promover válidos" }).click();
    await expect(page.getByText(/1 convênio\(s\) criado\(s\)/)).toBeVisible();
    await page.getByRole("link", { name: "Importações" }).click();

    await input.setInputFiles({
      name: "agreements_demo.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(
        await (
          await import("node:fs/promises")
        ).readFile("../data/samples/agreements_demo.csv"),
      ),
    });
    await page.getByRole("button", { name: "Processar arquivo" }).click();
    await expect(
      page.getByText(/Arquivo (processado|já processado)/),
    ).toBeVisible();
    await expect(page.getByRole("cell", { name: "9" }).first()).toBeVisible();
    await page.getByRole("link", { name: "agreements_demo.csv" }).click();
    await expect(page.getByText("Inconsistências identificadas")).toBeVisible();
    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: "Baixar CSV" }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/^import-.*-issues\.csv$/);
    await page.getByRole("link", { name: "Importações" }).click();

    await input.setInputFiles({
      name: validFileName,
      mimeType: "text/csv",
      buffer: Buffer.from(validCsv),
    });
    await page.getByRole("button", { name: "Processar arquivo" }).click();
    await expect(
      page.getByText(
        "Arquivo já processado: o resultado existente foi reutilizado.",
      ),
    ).toBeVisible();
  });

  test("enforces the viewer boundary in both UI and API", async ({
    page,
    request,
  }) => {
    await login(page, viewerEmail, viewerPassword!);
    await page.getByRole("link", { name: "Convênios" }).click();
    await expect(
      page.getByRole("button", { name: "Novo convênio" }),
    ).toHaveCount(0);
    await page.getByRole("link", { name: "Importações" }).click();
    await expect(page.getByText("Acesso somente leitura")).toBeVisible();
    await expect(page.getByRole("link", { name: "Usuários" })).toHaveCount(0);

    const loginResponse = await request.post("/api/v1/auth/login", {
      data: { email: viewerEmail, password: viewerPassword },
    });
    expect(loginResponse.ok()).toBeTruthy();
    const { access_token: token } = await loginResponse.json();
    const forbidden = await request.post("/api/v1/agencies", {
      headers: { Authorization: `Bearer ${token}` },
      data: {
        code: `E2E-DENIED-${runId}`,
        name: "Should not exist",
        acronym: "NO",
      },
    });
    expect(forbidden.status()).toBe(403);
  });

  test("manages users, reads audit history, and revokes the session on logout", async ({
    page,
    request,
  }) => {
    const managedEmail = `managed-${runId}@test.invalid`;
    const managedPassword = `Managed-${runId}-Aa9`;
    await login(page, adminEmail, adminPassword!);
    const bearerLogin = await request.post("/api/v1/auth/login", {
      data: { email: adminEmail, password: adminPassword },
    });
    const { access_token: token } = await bearerLogin.json();

    await page.getByRole("link", { name: "Usuários" }).click();
    await page.getByRole("button", { name: "Novo usuário" }).click();
    await page.getByLabel("Nome").fill(`E2E Managed ${runId}`);
    await page.getByLabel("E-mail").fill(managedEmail);
    await page.getByLabel("Perfil").selectOption("VIEWER");
    await page.getByLabel("Senha inicial").fill(managedPassword);
    await page.getByRole("button", { name: "Criar usuário" }).click();
    await expect(page.getByRole("dialog")).toBeHidden();
    await expect(page.getByText(managedEmail)).toBeVisible();

    await page.getByRole("link", { name: "Auditoria" }).click();
    await page.locator("#audit-action").fill("USER_CREATED");
    await page.locator("#audit-resource").fill("user");
    await expect(
      page.getByRole("cell", { name: "USER_CREATED" }).first(),
    ).toBeVisible();
    await expect(
      page.getByRole("cell", { name: "user" }).first(),
    ).toBeVisible();
    if (process.env.CAPTURE_SCREENSHOTS === "1") {
      await page.screenshot({ path: "../docs/screenshots/audit-desktop.png" });
    }

    await page.getByRole("button", { name: "Sair" }).click();
    await expect(
      page.getByRole("heading", { name: "Acesse sua conta" }),
    ).toBeVisible();
    expect(
      await page.evaluate(() => localStorage.getItem("municipaldata.token")),
    ).toBeNull();
    const revoked = await request.get("/api/v1/auth/me", {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(revoked.status()).toBe(401);
  });

  test("keeps the principal workflow usable on a mobile viewport", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await login(page, analystEmail, analystPassword!);
    await expect(
      page.getByRole("button", { name: "Abrir menu" }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Abrir menu" }).click();
    await expect(
      page.getByRole("navigation", { name: "Navegação principal" }),
    ).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(
      page.getByRole("button", { name: "Abrir menu" }),
    ).toBeFocused();
    await page.getByRole("button", { name: "Abrir menu" }).click();
    await page.getByRole("link", { name: "Municípios" }).click();
    await expect(
      page.getByRole("heading", { name: "Municípios" }),
    ).toBeVisible();
    await expect(
      page.getByRole("navigation", { name: "Navegação principal" }),
    ).toHaveCount(0);
    await page.waitForTimeout(250);

    if (process.env.CAPTURE_SCREENSHOTS === "1") {
      await page.screenshot({
        path: "../docs/screenshots/municipalities-mobile.png",
      });
    }
  });

  test("has no automatically detectable serious accessibility violations", async ({
    page,
  }) => {
    await login(page, analystEmail, analystPassword!);
    const results = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa"])
      .analyze();
    expect(results.violations).toEqual([]);
  });

  test("captures validated portfolio screens when requested", async ({
    page,
  }) => {
    await page.goto("/login");
    if (process.env.CAPTURE_SCREENSHOTS === "1") {
      await page.screenshot({ path: "../docs/screenshots/login-desktop.png" });
    }
    await login(page, analystEmail, analystPassword!);
    if (process.env.CAPTURE_SCREENSHOTS === "1") {
      await page.screenshot({
        path: "../docs/screenshots/dashboard-desktop.png",
      });
    }
    await expect(page.getByText("Maiores valores recebidos")).toBeVisible();
    await page.getByRole("link", { name: "Convênios" }).click();
    await expect(
      page.getByRole("heading", { name: "Convênios" }),
    ).toBeVisible();
    if (process.env.CAPTURE_SCREENSHOTS === "1") {
      await page.screenshot({
        path: "../docs/screenshots/agreements-desktop.png",
      });
    }
    await page.getByRole("link", { name: "Importações" }).click();
    await expect(
      page.getByRole("heading", { name: "Importação de planilhas" }),
    ).toBeVisible();
    if (process.env.CAPTURE_SCREENSHOTS === "1") {
      await page.screenshot({
        path: "../docs/screenshots/imports-desktop.png",
      });
    }
  });
});
