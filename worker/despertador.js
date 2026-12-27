/* Acorda o build da edição e o e-mail na hora certa: o cron do Cloudflare chama o workflow do
   GitHub, cujo `schedule` próprio chega a atrasar sete horas. */

const WORKFLOWS = "https://api.github.com/repos/Flavio-Nieland/Daily-Planner/actions/workflows";

// 06:00 de Brasília, igual ao `wrangler.toml`; qualquer outro cron é da edição
const CRON_EMAIL = "0 9 * * *";

export async function acordar(env, cron, buscar = fetch) {
  const arquivo = cron === CRON_EMAIL ? "email.yml" : "edicao.yml";
  if (!env.GITHUB_TOKEN) throw new Error("falta o secret GITHUB_TOKEN");
  const resposta = await buscar(`${WORKFLOWS}/${arquivo}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "Content-Type": "application/json",
      "User-Agent": "worker-estado",
    },
    body: JSON.stringify({ ref: "main" }),
  });
  if (!resposta.ok) throw new Error(`GitHub respondeu ${resposta.status}: ${await resposta.text()}`);
}
