import { strict as assert } from "node:assert";
import { test } from "node:test";

import worker from "./index.js";

const ambiente = (extra) => ({ TOKEN: "segredo", ESTADO: { get: async () => ({ peso: {} }) }, ...extra });
const pedir = (caminho, env, token) => worker.fetch(new Request("https://w.exemplo" + caminho,
  { headers: token ? { Authorization: "Bearer " + token } : {} }), env);

test("/zap sem token ou com token errado é recusado", async () => {
  const env = ambiente({ ZAP: "5500000000000" });
  for (const token of [null, "errado!"]) {
    const r = await pedir("/zap", env, token);
    assert.equal(r.status, 401);
    assert.ok(!(await r.text()).includes("5500000000000"));
  }
});

test("/zap sem o segredo configurado é 404", async () => {
  assert.equal((await pedir("/zap", ambiente(), "segredo")).status, 404);
});

test("/zap com token devolve o número", async () => {
  const r = await pedir("/zap", ambiente({ ZAP: "5500000000000" }), "segredo");
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), { numero: "5500000000000" });
});

test("/estado continua como estava", async () => {
  const r = await pedir("/estado", ambiente(), "segredo");
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), { peso: {} });
});
