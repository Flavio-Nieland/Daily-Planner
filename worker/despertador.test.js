import { strict as assert } from "node:assert";
import { test } from "node:test";

import { acordar } from "./despertador.js";
import worker from "./index.js";

test("dispara o workflow da edição na main", async () => {
  let pedido;
  await acordar({ GITHUB_TOKEN: "t" }, async (url, opcoes) => {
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
  await assert.rejects(acordar({ GITHUB_TOKEN: "t" }, negar), /401/);
  await assert.rejects(acordar({}, negar), /GITHUB_TOKEN/);
});

test("o Worker expõe o gatilho do cron", () => {
  assert.equal(typeof worker.scheduled, "function");
});
