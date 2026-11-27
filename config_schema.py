"""Pydantic-Schema für config.json.

Ziele:
  - Typen und Wertebereiche prüfen (z.B. context: int >= 512, compact_pct: 0..100)
  - Tolerant bleiben: ein fehlerhafter Wert fällt auf den Default zurück (mit Warnung),
    die restliche Config bleibt erhalten. Unbekannte Keys bleiben unangetastet.
  - Werte (z.B. API-Key) tauchen NIE in Meldungen auf, nur Feldname + Grund.
"""
from typing import Optional, List, Tuple
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class JarvisConfig(BaseModel):
    # Unbekannte Keys (allowed_paths, mcp_port, default_model, ...) bleiben erlaubt
    model_config = ConfigDict(extra="allow", validate_assignment=False)

    tool_mode: str = "edit"
    allowed_base: Optional[str] = None
    allowed_paths: Optional[List[str]] = None
    total_session_time: float = Field(0.0, ge=0)
    tavily_api_key: str = ""

    model_dir: Optional[str] = None
    llama_server: Optional[str] = None
    llama_cpp_dir: Optional[str] = None
    default_model: Optional[str] = None
    draft_model_dir: Optional[str] = None
    mtp_draft_model_dir: Optional[str] = None

    batch_size: int = Field(512, ge=1, le=65536)
    ubatch_size: int = Field(64, ge=1, le=65536)
    chat_template: str = ""
    context: int = Field(32768, ge=512, le=2_000_000)
    compact_pct: float = Field(70.0, ge=0, le=100)
    gemma_reasoning: bool = False
    confirm_tools: bool = False
    cpu_moe: bool = False
    n_cpu_moe: int = Field(15, ge=0, le=1000)
    extra_flags: str = ""

    # Zugriffsschutz (access_guard.py)
    allowed_ips: Optional[List[str]] = None
    allowed_hosts: Optional[List[str]] = None
    allowed_origins: Optional[List[str]] = None

    mcp_port: int = Field(8000, ge=1, le=65535)
    kokoro_url: str = "http://127.0.0.1:7865"
    kokoro_lang: str = "DE"
    kokoro_voice: Optional[str] = None
    kokoro_speed: float = Field(1.0, gt=0, le=4.0)
    kokoro_use_gpu: bool = True
    tts_max_chars: int = Field(3000, ge=1, le=100000)

    # Spracheingabe (stt.py)
    stt_model: str = "large-v3-turbo"
    stt_language: str = "de"

    @field_validator("chat_template")
    @classmethod
    def _template(cls, v: str) -> str:
        if v not in ("", "default", "qwen", "gemma"):
            raise ValueError("erlaubt: '', 'default', 'qwen', 'gemma'")
        return v

    @field_validator("stt_model")
    @classmethod
    def _stt_model(cls, v: str) -> str:
        if v not in ("large-v3-turbo", "small"):
            raise ValueError("erlaubt: 'large-v3-turbo', 'small'")
        return v

    @field_validator("stt_language")
    @classmethod
    def _stt_language(cls, v: str) -> str:
        if v not in ("de", "en", "auto"):
            raise ValueError("erlaubt: 'de', 'en', 'auto'")
        return v

    @field_validator("kokoro_url")
    @classmethod
    def _url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("muss mit http:// oder https:// beginnen")
        return v

    @field_validator("kokoro_lang")
    @classmethod
    def _lang(cls, v: str) -> str:
        return v.upper()


def validate_config(raw: dict) -> Tuple[dict, List[str]]:
    """Prüft ein Config-Dict. Rückgabe: (bereinigtes Dict, Warnungen).

    Fehlerhafte Felder werden entfernt (=> Default greift beim Lesen), alles andere
    bleibt exakt wie es war. Wirft nie eine Exception.
    """
    if not isinstance(raw, dict):
        return {}, ["config.json ist kein JSON-Objekt - ignoriert"]
    cleaned = dict(raw)
    # Reihenfolge der Keys bleibt erhalten, Fehler pro Durchlauf: Feld raus, neu prüfen
    warnings: List[str] = []
    for _ in range(len(raw) + 1):  # pro Durchlauf fallen kaputte Felder raus
        try:
            # exclude_unset: nur vorhandene Keys, dafür mit korrektem Typ ("32768" -> 32768)
            cleaned = JarvisConfig.model_validate(cleaned).model_dump(exclude_unset=True)
            break
        except ValidationError as e:
            bad = {err["loc"][0] for err in e.errors() if err["loc"]}
            if not bad:
                break
            for key in bad:
                reasons = [err["msg"] for err in e.errors() if err["loc"] and err["loc"][0] == key]
                warnings.append(f"'{key}': {reasons[0]} - Default wird verwendet")
                cleaned.pop(key, None)
    return cleaned, warnings
