import os
from dataclasses import dataclass

EXTRACTOR_URL = os.getenv("EXTRACTOR_URL", "http://localhost:8001")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gemma4")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0"))
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "300"))
LLM_CHUNK_CHARS = max(2000, int(os.getenv("LLM_CHUNK_CHARS", "12000")))
# "true": sendet response_format (vLLM, Ollama, LM Studio unterstützen das)
LLM_JSON_MODE = os.getenv("LLM_JSON_MODE", "true").lower() == "true"
LLM_VERIFY_SSL = os.getenv("LLM_VERIFY_SSL", "true").lower() == "true"


@dataclass(frozen=True)
class LLMSettings:
    """Verbindung zum Sprachmodell. Sie kommt nur aus der Umgebung (.env bzw. Helm-Values und Secret)."""
    base_url: str
    model: str
    api_key: str = ""
    json_mode: bool = True
    verify_ssl: bool = True


LLM = LLMSettings(LLM_BASE_URL, LLM_MODEL, LLM_API_KEY, LLM_JSON_MODE, LLM_VERIFY_SSL)

DATA_DIR = os.getenv("DATA_DIR", "./data")
# Adresse dieser App für andere (Link zum Bericht in spotter-ARC). Leer = Adresse, unter der die Oberfläche geöffnet ist
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")
# spotter-ARC: Adresse für den Server und (für den Link in der Oberfläche) für den Browser
SPOTTER_URL = os.getenv("SPOTTER_URL", "").rstrip("/")
SPOTTER_PUBLIC_URL = os.getenv("SPOTTER_PUBLIC_URL", "").rstrip("/")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))

# Langfuse-Tracing (optional; aktiv, sobald Public und Secret Key gesetzt sind)
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL", os.getenv("LANGFUSE_HOST", "http://localhost:3000"))
LANGFUSE_ENVIRONMENT = os.getenv("LANGFUSE_ENVIRONMENT", "default")
# false: Dokumenttext, Prompts und Antworten werden nicht an Langfuse übertragen, nur Metadaten
LANGFUSE_LOG_CONTENT = os.getenv("LANGFUSE_LOG_CONTENT", "true").lower() == "true"
TRACING_ENABLED = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY)
