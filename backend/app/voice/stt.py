"""
Speech-to-Text (spec section 17, 44).

Uses faster-whisper for local offline transcription. The STTProvider
interface allows plugging in a cloud STT later without changing callers.
"""
from __future__ import annotations

import asyncio
import io
import logging
import struct
from abc import ABC, abstractmethod

import numpy as np

logger = logging.getLogger("nova.voice.stt")

SAMPLE_RATE = 16000


class STTProvider(ABC):
    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, language: str = "en") -> str:
        """Transcribe raw 16-bit PCM audio (16 kHz mono) to text."""
        raise NotImplementedError


class WhisperSTTProvider(STTProvider):
    """
    Local faster-whisper provider. Model is loaded once at startup.
    Supported sizes: tiny, base, small, medium, large-v3
    """

    def __init__(self, model_size: str = "base", device: str = "cpu"):
        self._model_size = model_size
        self._device = device
        self._model = None

    def _load(self):
        if self._model is not None:
            return
        try:
            from faster_whisper import WhisperModel  # type: ignore[import]
        except ImportError:
            raise RuntimeError(
                "faster-whisper is not installed. Run: pip install faster-whisper"
            )
        import logging as sys_logging
        sys_logging.getLogger("faster_whisper").setLevel(sys_logging.WARNING)
        logger.info("Loading Whisper model '%s' on %s…", self._model_size, self._device)
        self._model = WhisperModel(self._model_size, device=self._device, compute_type="int8")
        logger.info("Whisper model loaded.")

    async def transcribe(self, audio_bytes: bytes, language: str = "en") -> str:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._transcribe_sync, audio_bytes, language)

    def _transcribe_sync(self, audio_bytes: bytes, language: str) -> str:
        self._load()
        # Convert raw int16 PCM to float32 numpy array
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        segments, _info = self._model.transcribe(audio_np, language=language, beam_size=5)
        text = " ".join(seg.text.strip() for seg in segments).strip()
        logger.debug("Transcribed: %r", text)
        return text


def build_stt(provider: str = "whisper", model_size: str = "base") -> STTProvider:
    if provider == "whisper":
        return WhisperSTTProvider(model_size=model_size)
    elif provider == "riva":
        return RivaSTTProvider()
    raise ValueError(f"Unknown STT provider: {provider}")


class RivaSTTProvider(STTProvider):
    """
    NVIDIA Riva STT provider for nemotron-asr-streaming via NIM API.
    """

    def __init__(self):
        try:
            import riva.client
        except ImportError:
            raise RuntimeError("nvidia-riva-client is not installed. Run: pip install nvidia-riva-client")

        import os
        # NVIDIA API key for ASR, read from the environment (backend/.env)
        api_key = os.environ.get("NVIDIA_API_KEY", "")
        function_id = "bb0837de-8c7b-481f-9ec8-ef5663e9c1fa"
        
        self.auth = riva.client.Auth(
            uri="grpc.nvcf.nvidia.com:443",
            use_ssl=True,
            metadata_args=[
                ("function-id", function_id),
                ("authorization", f"Bearer {api_key}")
            ]
        )
        self.asr_service = riva.client.ASRService(self.auth)
        self.config = riva.client.RecognitionConfig(
            encoding=riva.client.AudioEncoding.LINEAR_PCM,
            sample_rate_hertz=16000,
            audio_channel_count=1,
            language_code="en-US"
        )

    async def transcribe(self, audio_bytes: bytes, language: str = "en") -> str:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._transcribe_sync, audio_bytes)

    def _transcribe_sync(self, audio_bytes: bytes) -> str:
        logger.info("Sending %d bytes to Nemotron ASR Streaming...", len(audio_bytes))
        response = self.asr_service.offline_recognize(audio_bytes, self.config)
        if not response.results:
            return ""
        
        transcript = response.results[0].alternatives[0].transcript
        logger.debug("Nemotron ASR Transcribed: %r", transcript)
        return transcript
