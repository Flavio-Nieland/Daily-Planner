import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { acordar } from "./despertador.js";
import worker from "./index.js";

test("dispara o workflow da edição na main", async () => {
  let pedido;
  await acordar({ GITHUB_TOKEN: "t" }, "10 3 * * *", async (url, opcoes) => {
    pedido = { url, ...opcoes };
    return new Response(null, { status: 204 });
  });
  assert.match(pedido.url, /edicao\.yml\/dispatches$/);
  assert.equal(pedido.method, "POST");
  assert.equal(pedido.headers.Authorization, "Bearer t");
  assert.deepEqual(JSON.parse(pedido.body), { ref: "main" });
});

test("recusa do GitHub vira erro no painel, não silêncio", async () => {
  const negar = async () => new Response("Bad credentials", { status: 401 });
  await assert.rejects(acordar({ GITHUB_TOKEN: "t" }, "10 3 * * *", negar), /401/);
  await assert.rejects(acordar({}, "10 3 * * *", negar), /GITHUB_TOKEN/);
});

test("cada cron do wrangler.toml dispara o seu workflow", async (t) => {
  const toml = readFileSync(new URL("./wrangler.toml", import.meta.url), "utf8");
  const crons = JSON.parse(toml.match(/^crons = (\[.*\])/m)[1]);
  const urls = [];
  t.mock.method(globalThis, "fetch", async (url) => {
    urls.push(url.split("/").at(-2));
    return new Response(null, { status: 204 });
  });
  for (const cron of crons) await worker.scheduled({ cron }, { GITHUB_TOKEN: "t" });
  assert.deepEqual(crons, ["10 3 * * *", "0 6 * * *", "0 8 * * *", "0 9 * * *"]);
  assert.deepEqual(urls, ["edicao.yml", "edicao.yml", "edicao.yml", "email.yml"]);
});
