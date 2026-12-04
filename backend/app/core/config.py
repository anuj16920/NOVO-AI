"""
Centralized configuration for Nova — all 125 spec sections.

All environment-derived settings live here. The rest of the codebase
never touches os.environ directly.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


# ---------------------------------------------------------------------------
# Sub-configs
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AgentConfig:
    """Primary agent brain (spec §3, §4, §54)."""
    provider: str = field(default_factory=lambda: os.getenv("AGENT_PROVIDER", "nvidia"))
    model: str = field(
        default_factory=lambda: os.getenv(
            "AGENT_MODEL", "nvidia/nemotron-3-ultra-550b-a55b"
        )
    )
    api_key: str = field(default_factory=lambda: os.getenv("NVIDIA_API_KEY", ""))
    base_url: str = field(
        default_factory=lambda: os.getenv(
            "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"
        )
    )
    temperature: float = field(
        default_factory=lambda: float(os.getenv("AGENT_TEMPERATURE", "0.1"))
    )
    max_tokens: int = field(
        default_factory=lambda: int(os.getenv("AGENT_MAX_TOKENS", "4096"))
    )
    request_timeout_s: float = 90.0
    max_retries: int = 2


@dataclass(frozen=True)
class VisionConfig:
    """Vision / multimodal perception model (spec §7)."""
    provider: str = field(default_factory=lambda: os.getenv("VISION_PROVIDER", "nvidia"))
    model: str = field(
        default_factory=lambda: os.getenv(
            "VISION_MODEL", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
        )
    )
    api_key: str = field(default_factory=lambda: os.getenv("NVIDIA_API_KEY", ""))
    base_url: str = field(
        default_factory=lambda: os.getenv(
            "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"
        )
    )


@dataclass(frozen=True)
class STTConfig:
    """Speech-to-text configuration (spec §5)."""
    provider: str = field(default_factory=lambda: os.getenv("STT_PROVIDER", "whisper"))
    model: str = field(default_factory=lambda: os.getenv("STT_MODEL", "base"))
    language: str = field(default_factory=lambda: os.getenv("NOVA_LANGUAGE", "en"))
    # Riva/NVIDIA ASR specific
    riva_server: str = field(
        default_factory=lambda: os.getenv("RIVA_SERVER", "grpc.nvcf.nvidia.com:443")
    )
    riva_function_id: str = field(
        default_factory=lambda: os.getenv("RIVA_FUNCTION_ID", "bb0837de-8c7b-481f-9ec8-ef5663e9c1fa")
    )
    riva_api_key: str = field(default_factory=lambda: os.getenv("NVIDIA_API_KEY", ""))


@dataclass(frozen=True)
class TTSConfig:
    """Text-to-speech configuration (spec §6, §35)."""
    provider: str = field(default_factory=lambda: os.getenv("TTS_PROVIDER", "edge_tts"))
    voice: str = field(
        default_factory=lambda: os.getenv("TTS_VOICE", "en-US-GuyNeural")
    )
    speed: float = field(default_factory=lambda: float(os.getenv("TTS_SPEED", "1.0")))


@dataclass(frozen=True)
class EmbeddingConfig:
    """Semantic embedding model (spec §8)."""
    provider: str = field(default_factory=lambda: os.getenv("EMBEDDING_PROVIDER", "nvidia"))
    model: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_MODEL", "nvidia/nemotron-3-embed-1b"
        )
    )
    api_key: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_API_KEY",
            os.getenv("NVIDIA_API_KEY", "")
        )
    )
    base_url: str = field(
        default_factory=lambda: os.getenv(
            "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"
        )
    )


@dataclass(frozen=True)
class VoiceConfig:
    """Voice pipeline configuration (spec §32, §33)."""
    wake_word: str = field(
        default_factory=lambda: os.getenv("NOVA_WAKE_WORD", "hey nova")
    )
    mic_device: int | None = field(
        default_factory=lambda: (
            int(os.getenv("NOVA_MIC_DEVICE"))
            if os.getenv("NOVA_MIC_DEVICE") is not None
            else None
        )
    )
    language: str = field(default_factory=lambda: os.getenv("NOVA_LANGUAGE", "en"))


@dataclass(frozen=True)
class SecurityConfig:
    """Security layer configuration (spec §45–§48)."""
    require_confirmation_above: str = field(
        default_factory=lambda: os.getenv("NOVA_REQUIRE_CONFIRMATION_ABOVE_RISK", "MEDIUM")
    )
    confirm_high_risk: bool = field(
        default_factory=lambda: _bool(os.getenv("NOVA_CONFIRM_HIGH_RISK"), True)
    )
    confirm_critical: bool = field(
        default_factory=lambda: _bool(os.getenv("NOVA_CONFIRM_CRITICAL"), True)
    )
    dry_run: bool = field(
        default_factory=lambda: _bool(os.getenv("NOVA_DRY_RUN"), False)
    )


@dataclass(frozen=True)
class StorageConfig:
    """Persistent storage paths."""
    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("NOVA_DB_PATH", "./data/nova.db"))
    )
    log_path: Path = field(
        default_factory=lambda: Path(os.getenv("NOVA_LOG_PATH", "./data/logs"))
    )


# ---------------------------------------------------------------------------
# Root config
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class NovaConfig:
    agent: AgentConfig = field(default_factory=AgentConfig)
    vision: VisionConfig = field(default_factory=VisionConfig)
    stt: STTConfig = field(default_factory=STTConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    voice: VoiceConfig = field(default_factory=VoiceConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)

    # Legacy compat — some code still reads config.llm.*
    @property
    def llm(self):
        """Backward-compat shim mapping llm.* → agent.*"""
        class _Compat:
            api_key = self.agent.api_key
            base_url = self.agent.base_url
            model = self.agent.model
            request_timeout_s = self.agent.request_timeout_s
            max_retries = self.agent.max_retries
        return _Compat()

    def ensure_dirs(self) -> None:
        self.storage.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.storage.log_path.mkdir(parents=True, exist_ok=True)


config = NovaConfig()
