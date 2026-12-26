const { test, expect } = require("@playwright/test");

const apiUrl = process.env.E2E_API_URL;

function normalizarTexto(texto) {
  return String(texto || "").replace(/\u00a0/g, " ").trim();
}

async function expectTextoNormalizado(locator, esperado) {
  await expect
    .poll(async () => normalizarTexto(await locator.textContent()))
    .toBe(esperado);
}

async function configurarApiFrontend(page) {
  if (apiUrl) {
    await page.addInitScript((url) => {
      window.APP_API_BASE_URL = url;
    }, apiUrl);
  }
}

function monitorarPagina(page) {
  const pageErrors = [];
  const consoleErrors = [];
  const httpErrors = [];
  const excecoesHttp = [];

  const correspondeExcecao = (status, url) =>
    excecoesHttp.some(
      (regra) =>
        regra.status === status &&
        (!regra.urlIncludes || url.includes(regra.urlIncludes))
    );

  const correspondeConsoleEsperado = (texto) =>
    excecoesHttp.some((regra) =>
      texto.includes(`status of ${regra.status}`)
    );

  page.on("pageerror", (erro) => {
    pageErrors.push(erro.message);
  });

  page.on("console", (msg) => {
    if (msg.type() === "error") {
      const texto = msg.text();
      if (!correspondeConsoleEsperado(texto)) {
        consoleErrors.push(texto);
      }
    }
  });

  page.on("response", async (resposta) => {
    const status = resposta.status();
    const url = resposta.url();
    if (status >= 400 && !correspondeExcecao(status, url)) {
      const corpo = await resposta.text().catch(() => "");
      httpErrors.push(`${status} ${url} ${corpo}`.trim());
    }
  });

  return {
    permitirHttp(status, urlIncludes = "") {
      excecoesHttp.push({ status, urlIncludes });
    },
    limparPermissoesHttp() {
      excecoesHttp.length = 0;
    },
    validarSemErros() {
      expect(pageErrors, `pageerror: ${pageErrors.join(" | ")}`).toEqual([]);
      expect(
        consoleErrors,
        `console.error: ${consoleErrors.join(" | ")}`
      ).toEqual([]);
      expect(
        httpErrors,
        `respostas HTTP >= 400 inesperadas: ${httpErrors.join(" | ")}`
      ).toEqual([]);
    },
  };
}

test("rejeita login inválido com HTTP 401 e permanece em login.html", async ({
  page,
}) => {
  await configurarApiFrontend(page);
  const monitor = monitorarPagina(page);
  monitor.permitirHttp(401, "/Motoboy/auth");

  await page.goto("/login.html");
  await page.locator("#email").fill("inexistente-e2e@teste.com");
  await page.locator("#senha").fill("SenhaErrada123");
  await page.locator("#form-login button[type=submit]").click();

  await expect(page.locator("#mensagem-login")).toContainText(
    "Credenciais inválidas"
  );
  await expect(page).toHaveURL(/login\.html/);
  const token = await page.evaluate(() => localStorage.getItem("access_token"));
  expect(token).toBeNull();

  monitor.validarSemErros();
});

test("percorre fluxo principal, valida valores exatos, gerencia motos e faz logout", async ({
  page,
}) => {
  await configurarApiFrontend(page);
  const monitor = monitorarPagina(page);

  const identificador = `${Date.now()}-${Math.random().toString(16).slice(2, 8)}`;
  const email = `e2e-${identificador}@gmail.com`;
  const senha = "TesteE2E!2026";
  const hoje = new Date();
  const data = [
    hoje.getFullYear(),
    String(hoje.getMonth() + 1).padStart(2, "0"),
    String(hoje.getDate()).padStart(2, "0"),
  ].join("-");
  const dataInicio = new Date(hoje.getFullYear(), hoje.getMonth(), 1);
  const inicio = [
    dataInicio.getFullYear(),
    String(dataInicio.getMonth() + 1).padStart(2, "0"),
    "01",
  ].join("-");

  // 1. Cadastro
  await page.goto("/cadastro.html");
  await page.locator("#nome").fill("Usuário E2E");
  await page.locator("#email").fill(email);
  await page.locator("#idade").fill("30");
  await page.locator("#senha").fill(senha);
  await page.locator("#confirmacao-senha").fill(senha);
  await page.locator("#form-cadastro button[type=submit]").click();
  await expect(page.locator("#mensagem-cadastro")).toContainText("sucesso", {
    timeout: 15_000,
  });
  await expect(page).toHaveURL(/login\.html/, { timeout: 15_000 });

  // 2. Login (o dashboard inicial antes da primeira moto pode receber 404 esperado)
  monitor.permitirHttp(404, "/dashboard/resumo");
  monitor.permitirHttp(404, "/abastecimento/list");
  monitor.permitirHttp(404, "/manutencao/list");

  await page.locator("#email").fill(email);
  await page.locator("#senha").fill(senha);
  await page.locator("#form-login button[type=submit]").click();
  await expect(page).toHaveURL(/index\.html/, { timeout: 15_000 });

  // 3. Cadastro da primeira moto
  const modeloMoto1 = `CG E2E ${identificador}`;
  await page.goto("/criar-moto.html");
  monitor.limparPermissoesHttp();

  await page.locator("#marca").fill("Honda");
  await page.locator("#modelo").fill(modeloMoto1);
  await page.locator("#ano").fill(String(hoje.getFullYear()));
  await page.locator("#quilometragem").fill("10000");
  await page.locator("#consumo").fill("35");
  await page.locator("#form-moto button[type=submit]").click();
  await expect(page).toHaveURL(/minha-moto\.html/, { timeout: 15_000 });
  await expect(page.locator("#moto-titulo")).toContainText(modeloMoto1);

  // 4. Registro de dia de trabalho
  await page.goto("/registrar.html");
  await page.locator("#data").fill(data);
  await page.locator("#ganhos").fill("300");
  await page.locator("#km-inicial").fill("10000");
  await page.locator("#km-final").fill("10100");
  await page.locator("#form-registro button[type=submit]").click();
  await expect(page.locator("#mensagem-registro")).toContainText(
    "registrado com sucesso"
  );

  // 5. Registro de combustível (R$ 50,00) e manutenção (R$ 20,00)
  await page.goto("/gastos.html");
  await page.locator("#tipo").selectOption("abastecimento");
  await page.locator("#valor").fill("50");
  await page.locator("#data").fill(data);
  await page.locator("#quilometragem").fill("10050");
  await page.locator("#posto").fill("Posto teste E2E");
  await page.locator("#litros").fill("5");
  await page.locator("#form-gasto button[type=submit]").click();
  await expect(page.locator("#mensagem-gasto")).toContainText(
    "registrado com sucesso"
  );

  await page.locator("#tipo").selectOption("manutencao");
  await page.locator("#valor").fill("20");
  await page.locator("#data").fill(data);
  await page.locator("#quilometragem").fill("10060");
  await page.locator("#descricao").fill("Revisão E2E");
  await page.locator("#form-gasto button[type=submit]").click();
  await expect(page.locator("#mensagem-gasto")).toContainText(
    "registrado com sucesso"
  );

  // 6. Validação exata do dashboard (valores normalizados)
  await page.goto("/index.html");
  await expectTextoNormalizado(page.locator("#lucro-liquido"), "R$ 230,00");
  await expectTextoNormalizado(page.locator("#ganhos"), "R$ 300,00");
  await expectTextoNormalizado(page.locator("#gastos"), "R$ 0,70/km");
  await expectTextoNormalizado(page.locator("#km-rodados"), "100 km");

  const textoGastosRecentes = normalizarTexto(
    await page.locator("#lista-gastos-recentes").textContent()
  );
  expect(textoGastosRecentes).toContain("Abastecimento");
  expect(textoGastosRecentes).toContain("R$ 50,00");
  expect(textoGastosRecentes).toContain("Manutenção");
  expect(textoGastosRecentes).toContain("R$ 20,00");

  // 7. Validação exata do relatório (valores normalizados)
  await page.goto("/relatorio.html");
  await page.locator("#data-inicio").fill(inicio);
  await page.locator("#data-fim").fill(data);
  await page.locator("#form-relatorio button[type=submit]").click();
  await expect(page.locator("#mensagem-relatorio")).toContainText(
    "atualizado com sucesso"
  );
  await expectTextoNormalizado(page.locator("#total-ganhos"), "R$ 300,00");
  await expectTextoNormalizado(page.locator("#total-gastos"), "R$ 70,00");
  await expectTextoNormalizado(page.locator("#lucro-liquido"), "R$ 230,00");
  await expectTextoNormalizado(page.locator("#km-rodados"), "100 km");
  await expectTextoNormalizado(page.locator("#dias-trabalhados"), "1 dia");
  await expectTextoNormalizado(page.locator("#media-ganhos"), "R$ 300,00");
  await expectTextoNormalizado(page.locator("#media-gastos"), "R$ 70,00");
  await expectTextoNormalizado(page.locator("#media-lucro"), "R$ 230,00");
  await expectTextoNormalizado(page.locator("#custo-km"), "R$ 0,70/km");

  // 8. Segunda moto, bloqueio de exclusão da ativa, troca de ativa e exclusão da não-ativa
  const modeloMoto2 = `Fazer E2E ${identificador}`;
  await page.goto("/criar-moto.html");
  await page.locator("#marca").fill("Yamaha");
  await page.locator("#modelo").fill(modeloMoto2);
  await page.locator("#ano").fill(String(hoje.getFullYear()));
  await page.locator("#quilometragem").fill("5000");
  await page.locator("#consumo").fill("38");
  await page.locator("#form-moto button[type=submit]").click();
  await expect(page).toHaveURL(/minha-moto\.html/, { timeout: 15_000 });

  const seletorMoto = page.locator("#moto-ativa");
  await expect(seletorMoto).toBeVisible();

  // Tenta excluir moto ativa -> bloqueado
  await page.locator("#btn-excluir-moto").click();
  await expect(page.locator("#mensagem-moto-ativa")).toContainText(
    "Ative outra moto antes de excluir a moto ativa."
  );

  const opcoesMotos = await seletorMoto.locator("option").evaluateAll((opts) =>
    opts.map((opt) => ({ value: opt.value, text: opt.textContent || "" }))
  );
  const opcaoMoto1 = opcoesMotos.find((o) => o.text.includes(modeloMoto1));
  const opcaoMoto2 = opcoesMotos.find((o) => o.text.includes(modeloMoto2));
  expect(opcaoMoto1).toBeTruthy();
  expect(opcaoMoto2).toBeTruthy();

  // Ativa a segunda moto
  await seletorMoto.selectOption(opcaoMoto2.value);
  await page.locator("#btn-trocar-moto").click();
  await expect(page.locator("#mensagem-moto-ativa")).toContainText(
    "Moto ativa alterada com sucesso."
  );
  await expect(page.locator("#moto-titulo")).toContainText(modeloMoto2);

  // Exclui a primeira moto (agora não-ativa)
  await seletorMoto.selectOption(opcaoMoto1.value);
  page.once("dialog", (dialog) => dialog.accept());
  await Promise.all([
    page.waitForLoadState("load"),
    page.locator("#btn-excluir-moto").click(),
  ]);
  await expect(page.locator("#moto-titulo")).toContainText(modeloMoto2);
  await expect(page.locator("#moto-ativa")).toHaveCount(0);

  // 9. Logout e bloqueio de acesso direto a index.html
  await page.locator("#btn-logout").click();
  await expect(page).toHaveURL(/login\.html/, { timeout: 15_000 });
  const tokenAposLogout = await page.evaluate(() =>
    localStorage.getItem("access_token")
  );
  expect(tokenAposLogout).toBeNull();

  await page.goto("/index.html");
  await expect(page).toHaveURL(/login\.html/, { timeout: 15_000 });

  monitor.validarSemErros();
});
