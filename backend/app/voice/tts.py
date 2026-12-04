"""
Text-to-Speech (spec section 19).

Uses edge-tts (free, high-quality Microsoft neural voices) with
playsound for reliable Windows audio playback.
"""
from __future__ import annotations

import asyncio
import logging
import os
import tempfile
from abc import ABC, abstractmethod

logger = logging.getLogger("nova.voice.tts")


class TTSProvider(ABC):
    @abstractmethod
    async def speak(self, text: str, stop_event: asyncio.Event | None = None) -> None:
        """Speak text. Should stop early if stop_event is set."""
        raise NotImplementedError

    @abstractmethod
    def stop(self) -> None:
        """Immediately stop speaking."""
        raise NotImplementedError


class EdgeTTSProvider(TTSProvider):
    """
    Microsoft Edge TTS via the edge-tts package.
    High-quality neural voices, requires internet.
    Uses playsound for reliable Windows audio output.
    """

    def __init__(self, voice: str = "en-US-GuyNeural"):
        self._voice = voice
        self._stop_event: asyncio.Event | None = None
        self._current_file: str | None = None

    async def speak(self, text: str, stop_event: asyncio.Event | None = None) -> None:
        try:
            import edge_tts  # type: ignore[import]
        except ImportError:
            logger.error("edge-tts is not installed. Run: pip install edge-tts")
            return

        self._stop_event = stop_event or asyncio.Event()

        try:
            communicate = edge_tts.Communicate(text, self._voice)

            # Collect all audio data first
            audio_data = b""
            async for chunk in communicate.stream():
                if self._stop_event.is_set():
                    logger.info("TTS interrupted during download.")
                    return
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]

            if not audio_data or self._stop_event.is_set():
                return

            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                f.write(audio_data)
                tmp_path = f.name
            self._current_file = tmp_path

            logger.info("TTS audio saved (%d bytes), playing via playsound...", len(audio_data))

            # Play in executor thread so we don't block the event loop
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._play_file, tmp_path)

        except Exception as e:
            logger.error("TTS error: %s", e, exc_info=True)
        finally:
            self._cleanup()

    def _play_file(self, path: str) -> None:
        """Play an MP3 file using playsound (runs in thread)."""
        try:
            from playsound import playsound
            playsound(path)
            logger.info("TTS playback complete.")
        except Exception as e:
            logger.error("playsound error: %s, trying winsound fallback...", e)
            self._play_file_fallback(path)

    def _play_file_fallback(self, path: str) -> None:
        """Fallback: use PowerShell to play."""
        try:
            import subprocess
            subprocess.run(
                ["powershell", "-WindowStyle", "Hidden", "-Command",
                 f'(New-Object Media.SoundPlayer "{path}").PlaySync()'],
                timeout=30, capture_output=True
            )
        except Exception as e:
            logger.error("Fallback playback also failed: %s", e)

    def _cleanup(self) -> None:
        if self._current_file:
            try:
                os.unlink(self._current_file)
            except Exception:
                pass
            self._current_file = None

    def stop(self) -> None:
        if self._stop_event:
            self._stop_event.set()


class Pyttsx3TTSProvider(TTSProvider):
    """Offline Windows SAPI TTS via pyttsx3. Robotic but works offline."""

    def __init__(self):
        self._engine = None
        self._speaking = False

    def _get_engine(self):
        if self._engine is None:
            try:
                import pyttsx3  # type: ignore[import]
                self._engine = pyttsx3.init()
                self._engine.setProperty("rate", 175)
            except Exception as e:
                raise RuntimeError(f"pyttsx3 failed to initialize: {e}")
        return self._engine

    async def speak(self, text: str, stop_event: asyncio.Event | None = None) -> None:
        loop = asyncio.get_event_loop()
        self._speaking = True
        await loop.run_in_executor(None, self._speak_sync, text)

    def _speak_sync(self, text: str) -> None:
        try:
            engine = self._get_engine()
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            logger.error("pyttsx3 TTS error: %s", e)
        finally:
            self._speaking = False

    def stop(self) -> None:
        if self._engine and self._speaking:
            try:
                self._engine.stop()
            except Exception:
                pass


def build_tts(provider: str = "edge_tts") -> TTSProvider:
    if provider == "edge_tts":
        voice = os.getenv("NOVA_TTS_VOICE", "en-US-GuyNeural")
        logger.info("Using Edge TTS with voice: %s", voice)
        return EdgeTTSProvider(voice=voice)
    if provider == "pyttsx3":
        return Pyttsx3TTSProvider()
    raise ValueError(f"Unknown TTS provider: {provider}")
