"""Verbindung zum lokalen LLM über die OpenAI-kompatible Chat-Completions-API."""
import json
import re

import httpx

import config
import tracing

HEADERS = {"Authorization": f"Bearer {config.LLM_API_KEY}"} if config.LLM_API_KEY else {}


def _client(timeout: float) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=timeout, verify=config.LLM_VERIFY_SSL, headers=HEADERS)


async def ask(name: str, system: str, user: str, schema: dict) -> dict:
    """Anfrage stellen und das JSON-Objekt aus der Antwort liefern. name: Bezeichnung im Tracing."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    payload = {"model": config.LLM_MODEL, "messages": messages, "temperature": config.LLM_TEMPERATURE}
    if config.LLM_JSON_MODE:
        payload["response_format"] = {"type": "json_schema", "json_schema": {"name": "antwort", "strict": True, "schema": schema}}
    with tracing.observe(name, as_type="generation", model=config.LLM_MODEL,
                         model_parameters={"temperature": config.LLM_TEMPERATURE, "json_mode": config.LLM_JSON_MODE},
                         input=tracing.content(messages)) as span:
        data = await _post(payload)
        try:
            content = data["choices"][0]["message"].get("content") or ""
        except (KeyError, IndexError, TypeError, AttributeError):
            raise ValueError("unerwartetes Antwortformat")
        span.update(output=tracing.content(content), usage_details=_usage(data))
    return parse_json(content)


async def _post(payload: dict):
    url = f"{config.LLM_BASE_URL}/chat/completions"
    async with _client(config.LLM_TIMEOUT) as client:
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
    result = {"llm_base_url": config.LLM_BASE_URL, "llm_model": config.LLM_MODEL}
    try:
        async with _client(5) as client:
            r = await client.get(f"{config.LLM_BASE_URL}/models")
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        return {**result, "llm": f"nicht erreichbar ({exc.__class__.__name__})"}
    if r.status_code != 200:
        return {**result, "llm": f"Fehler {r.status_code}"}
    try:
        models = [m.get("id") for m in r.json().get("data") or [] if m.get("id")]
    except (ValueError, AttributeError):
        return {**result, "llm": "Antwort ist keine OpenAI-kompatible Modellliste"}
    wanted = {config.LLM_MODEL, f"{config.LLM_MODEL}:latest"}  # Ollama: "gemma4" entspricht "gemma4:latest"
    return {**result, "llm": "ok" if not models or wanted & set(models) else "model_missing", "llm_models": models}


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
