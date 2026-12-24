/* Acorda o build da edição na hora certa: o cron do Cloudflare chama o workflow do GitHub,
   cujo `schedule` próprio chega a atrasar sete horas. */

const WORKFLOW =
  "https://api.github.com/repos/Flavio-Nieland/Daily-Planner/actions/workflows/edicao.yml/dispatches";

export async function acordar(env, buscar = fetch) {
  if (!env.GITHUB_TOKEN) throw new Error("falta o secret GITHUB_TOKEN");
  const resposta = await buscar(WORKFLOW, {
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
