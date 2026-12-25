"""Verbindung zum lokalen LLM über die OpenAI-kompatible Chat-Completions-API."""
import json
import re

import httpx

import config
import tracing
from llm import connection


def _client(timeout: float, headers: dict) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=timeout, verify=config.LLM_VERIFY_SSL, headers=headers)


async def ask(name: str, system: str, user: str, schema: dict, max_tokens: int = 0) -> dict:
    """Anfrage stellen und das JSON-Objekt aus der Antwort liefern. name: Bezeichnung im Tracing. max_tokens: 0 = keine Grenze."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    server = connection.current()
    payload = {"model": server.model, "messages": messages, "temperature": config.LLM_TEMPERATURE}
    if max_tokens:
        payload["max_tokens"] = max_tokens
    if config.LLM_JSON_MODE:
        payload["response_format"] = {"type": "json_schema", "json_schema": {"name": "antwort", "strict": True, "schema": schema}}
    with tracing.observe(name, as_type="generation", model=server.model,
                         model_parameters={"temperature": config.LLM_TEMPERATURE, "json_mode": config.LLM_JSON_MODE},
                         input=tracing.content(messages)) as span:
        data = await _post(server, payload)
        try:
            content = data["choices"][0]["message"].get("content") or ""
        except (KeyError, IndexError, TypeError, AttributeError):
            raise ValueError("unerwartetes Antwortformat")
        span.update(output=tracing.content(content), usage_details=_usage(data))
        if max_tokens and data["choices"][0].get("finish_reason") == "length":
            raise ValueError(f"nach {max_tokens} Token abgeschnitten")
    return parse_json(content)


async def _post(server: connection.Connection, payload: dict):
    url = f"{server.base_url}/chat/completions"
    async with _client(config.LLM_TIMEOUT, server.headers) as client:
        resp = await client.post(url, json=payload)
        if resp.status_code == 400 and "temperature" in resp.text:  # manche Modelle lassen die Temperatur nicht einstellen
            payload = {key: value for key, value in payload.items() if key != "temperature"}
            resp = await client.post(url, json=payload)
        if resp.status_code in (400, 422) and config.LLM_JSON_MODE:  # Server kennt kein JSON-Schema: einfacher JSON-Modus
            resp = await client.post(url, json={**payload, "response_format": {"type": "json_object"}})
    resp.raise_for_status()
    return resp.json()


def _usage(data: dict) -> dict | None:
    usage = data.get("usage") or {}
    counts = {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens")}
    return {key: n for key, n in counts.items() if isinstance(n, int)} or None


def parse_json(content: str) -> dict:
    """JSON-Objekt aus der Antwort lösen, auch mit Denk-Text oder Code-Block drumherum."""
    content = re.sub(r"<think>.*?</think>", "", content or "", flags=re.S).strip()
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content)
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.S)
        if not match:
            raise ValueError("kein gültiges JSON")
        data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise ValueError("kein JSON-Objekt")
    return data


async def check() -> dict:
    """Prüft, ob der KI-Server erreichbar ist und das eingestellte Modell kennt."""
    server = connection.current()
    status, models = await _models(server.base_url, server.headers)
    return {"llm_base_url": server.base_url, "llm_model": server.model, "llm": status or _known(server.model, models), "llm_models": models,
            "llm_custom": server.custom}


async def check_model(base_url: str, model: str, headers: dict) -> str:
    """Zustand eines weiteren Modells (Embeddings, Reranker): ok, model_missing oder Fehlertext."""
    status, models = await _models(base_url, headers)
    return status or _known(model, models)


def _known(model: str, models: list[str]) -> str:
    """Ollama: "gemma4" entspricht "gemma4:latest". Ohne Modellliste lässt sich nichts prüfen."""
    return "ok" if not models or {model, f"{model}:latest"} & set(models) else "model_missing"


async def _models(base_url: str, headers: dict) -> tuple[str, list[str]]:
    """Liefert (Fehlertext oder leer, Namen der Modelle)."""
    try:
        async with _client(5, headers) as client:
            r = await client.get(f"{base_url}/models")
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        return f"nicht erreichbar ({exc.__class__.__name__})", []
    if r.status_code != 200:
        return f"Fehler {r.status_code}", []
    try:
        return "", [m.get("id") for m in r.json().get("data") or [] if m.get("id")]
    except (ValueError, AttributeError):
        return "Antwort ist keine OpenAI-kompatible Modellliste", []


def error_text(exc: Exception) -> str:
    """KI-Fehler in einen lesbaren Satz übersetzen."""
    if isinstance(exc, httpx.HTTPStatusError):
        try:  # OpenAI-/Ollama-Fehlerformat
            detail = exc.response.json().get("error", {})
            detail = detail.get("message") if isinstance(detail, dict) else detail
        except (ValueError, AttributeError):
            detail = None
        return f"KI-Fehler {exc.response.status_code}: {detail or exc.response.text[:300]}"
    if isinstance(exc, httpx.TimeoutException):
        return "Die KI hat nicht rechtzeitig geantwortet."
    if isinstance(exc, (httpx.HTTPError, httpx.InvalidURL)):
        return f"KI nicht erreichbar ({exc.__class__.__name__})."
    return f"KI-Antwort war unbrauchbar: {exc}"
