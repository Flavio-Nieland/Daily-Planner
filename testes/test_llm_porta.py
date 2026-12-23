"""A porta do modelo: as três lições do ADR 0001 viradas em código."""

import pytest

from planner import llm


def _responde(monkeypatch, *resultados, **extra):
    fila = list(resultados)
    monkeypatch.setattr(llm, "_chamar", lambda prompt, modelo: {"result": fila.pop(0), **extra})
    return fila


def test_resposta_truncada_vira_erro_com_pista(monkeypatch):
    """Sem isto o truncamento chega como JSONDecodeError e não se acha a causa."""
    _responde(monkeypatch, '{"a": "cami', stop_reason="max_tokens")
    with pytest.raises(RuntimeError, match="truncada"):
        llm.gerar_json("qualquer")


def test_limite_da_assinatura_vira_erro_com_o_motivo(monkeypatch):
    _responde(monkeypatch, "You've hit your session limit", is_error=True)
    with pytest.raises(RuntimeError, match="session limit"):
        llm.gerar_json("qualquer")


def test_json_invalido_tenta_de_novo(monkeypatch):
    fila = _responde(monkeypatch, "{torto", '{"a": 1}')
    assert llm.gerar_json("qualquer") == {"a": 1}
    assert fila == []


def test_json_invalido_duas_vezes_vira_erro(monkeypatch):
    _responde(monkeypatch, "", "")
    with pytest.raises(ValueError):
        llm.gerar_json("qualquer")


def test_cerca_de_markdown_e_removida(monkeypatch):
    _responde(monkeypatch, '```json\n{"a": 1}\n```')
    assert llm.gerar_json("qualquer") == {"a": 1}


def test_chave_de_api_nao_chega_ao_claude(monkeypatch):
    """Com ela no ambiente, o Claude Code cobraria da API em vez de usar a assinatura."""
    visto = {}

    def rodar(comando, **k):
        visto.update(k["env"])
        return type("p", (), {"stdout": '{"result": "{}"}', "stderr": "", "returncode": 0})()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr(llm.subprocess, "run", rodar)
    llm.gerar_json("qualquer")
    assert "ANTHROPIC_API_KEY" not in visto


def test_campo_aceita_os_nomes_que_o_modelo_inventa():
    assert llm.campo({"esforço": "x"}, "esforco", "esforço") == "x"
    assert llm.campo({}, "nada", padrao="—") == "—"
    with pytest.raises(KeyError):
        llm.campo({}, "obrigatorio")


def test_campo_ignora_valor_vazio():
    assert llm.campo({"a": "", "b": "vale"}, "a", "b") == "vale"


def test_texto_junta_lista_onde_o_schema_pedia_string():
    assert llm.texto(["uma frase", "outra"]) == "uma frase outra"
    assert llm.texto(" limpo ") == "limpo"
