"""Konfiguration. Alle Werte kommen aus der Umgebung (.env bzw. Helm-Values und Secret)."""
import os


def _flag(name: str) -> bool:
    """Schalter, der ohne Angabe an ist."""
    return os.getenv(name, "true").lower() == "true"


EXTRACTOR_URL = os.getenv("EXTRACTOR_URL", "http://localhost:8001")

# Sprachmodell (OpenAI-kompatible Schnittstelle)
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gemma4")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0"))
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "300"))
LLM_CHUNK_CHARS = max(2000, int(os.getenv("LLM_CHUNK_CHARS", "12000")))
# "true": sendet response_format (vLLM, Ollama, LM Studio unterstützen das)
LLM_JSON_MODE = _flag("LLM_JSON_MODE")
LLM_VERIFY_SSL = _flag("LLM_VERIFY_SSL")

# Datenordner und Adressen
DATA_DIR = os.getenv("DATA_DIR", "./data")
# Adresse dieser App für andere (Link zum Bericht in spotter-ARC). Leer = Adresse, unter der die Oberfläche geöffnet ist
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")
# spotter-ARC: Adresse für den Server und (für den Link in der Oberfläche) für den Browser
SPOTTER_URL = os.getenv("SPOTTER_URL", "").rstrip("/")
SPOTTER_PUBLIC_URL = os.getenv("SPOTTER_PUBLIC_URL", "").rstrip("/")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))

# Nur Personen mit dieser Rolle in Keycloak dürfen Prompts ändern (auth.py).
# Allein ein ausdrückliches "false" schaltet die Prüfung ab, für den Betrieb ohne Anmeldeportal
ADMIN_LOGIN = os.getenv("ADMIN_LOGIN", "true").strip().lower() != "false"
ADMIN_ROLE = os.getenv("ADMIN_ROLE", "").strip() or "probe-arc-admin"
KEYCLOAK_ISSUER = os.getenv("KEYCLOAK_ISSUER", "").strip().rstrip("/")       # https://<keycloak>/realms/<realm>
KEYCLOAK_JWKS_URL = os.getenv("KEYCLOAK_JWKS_URL", "").strip()               # leer = aus KEYCLOAK_ISSUER abgeleitet
KEYCLOAK_CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "").strip()             # Client des Portals, leer = nicht geprüft

# Langfuse-Tracing (optional; aktiv, sobald Public und Secret Key gesetzt sind)
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL", os.getenv("LANGFUSE_HOST", "http://localhost:3000"))
LANGFUSE_ENVIRONMENT = os.getenv("LANGFUSE_ENVIRONMENT", "default")
# false: Dokumenttext, Prompts und Antworten werden nicht an Langfuse übertragen, nur Metadaten
LANGFUSE_LOG_CONTENT = _flag("LANGFUSE_LOG_CONTENT")
TRACING_ENABLED = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY)
