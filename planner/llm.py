"""Uma porta só para o modelo: Claude Haiku pela assinatura, via `claude -p`.

No PC vale o login do Claude Code; no Actions, o CLAUDE_CODE_OAUTH_TOKEN.

Duas lições que custaram caro no teste com conteúdo real (ADR 0001):

1. **Repetir o schema completo em cada prompt.** Dizer "JSON igual ao padrão" fez o modelo
   devolver `horario` por `hora` e `quantidade` por `qtd`.
2. **Normalizar chaves de qualquer jeito.** Mesmo com o schema repetido o modelo varia;
   aceitar a lista de nomes possíveis por campo evita a folha sumir por KeyError.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

MODELO = "claude-haiku-5-5"
# Álbum e Música dependem de fato certo, e o Haiku errou data e posição de escala no teste.
MODELO_FATOS = "claude-sonnet-5-6"
TENTATIVAS = 2
TEMPO_LIMITE = 420          # s; um ciclo da dieta leva uns 3 minutos
SISTEMA = "Você escreve conteúdo para um jornal pessoal. Responda apenas com JSON válido."


def _chamar(prompt: str, modelo: str) -> dict:
    # Chave de API no ambiente teria precedência sobre a assinatura e geraria cobrança.
    ambiente = {k: v for k, v in os.environ.items()
                if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    processo = subprocess.run(
        ["claude", "-p", "--model", modelo, "--output-format", "json", "--tools", "",
         "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
         "--system-prompt", SISTEMA],
        input=prompt, capture_output=True, text=True, encoding="utf-8",
        timeout=TEMPO_LIMITE, cwd=tempfile.gettempdir(), env=ambiente)
    try:
        return json.loads(processo.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude -p saiu com código {processo.returncode}: "
                           f"{processo.stderr.strip()[:200]}") from None


def _limpar(texto: str) -> str:
    sem_cerca = re.sub(r"^```(?:json)?\s*", "", texto.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s*```$", "", sem_cerca.strip()).strip()


def gerar_json(prompt: str, modelo: str = MODELO) -> dict:
    for tentativa in range(1, TENTATIVAS + 1):
        resposta = _chamar(prompt, modelo)
        uso = resposta.get("usage") or {}
        print(f"  llm: {modelo}, {uso.get('output_tokens')} tokens de saída, "
              f"{resposta.get('duration_ms', 0) / 1000:.0f}s, tentativa {tentativa}", file=sys.stderr)
        if resposta.get("is_error"):
            raise RuntimeError(f"o Claude recusou: {str(resposta.get('result'))[:200]}")
        if resposta.get("stop_reason") == "max_tokens":
            raise RuntimeError("resposta truncada no limite de tokens")
        try:
            return json.loads(_limpar(resposta.get("result") or ""), strict=False)
        except json.JSONDecodeError:
            if tentativa == TENTATIVAS:
                raise


def campo(dados: dict, *nomes: str, padrao=None):
    """O primeiro nome que existir. É a normalização de chaves, em cinco linhas."""
    for nome in nomes:
        if nome in dados and dados[nome] not in (None, "", []):
            return dados[nome]
    if padrao is None:
        raise KeyError(f"nenhum destes campos veio na resposta: {', '.join(nomes)}")
    return padrao


def texto(valor) -> str:
    """O modelo às vezes manda lista onde o schema pedia string."""
    if isinstance(valor, list):
        return " ".join(str(x).strip() for x in valor if str(x).strip())
    return str(valor).strip()
