"""
Wake-word detector (spec section 18).

Listens continuously on the microphone in a background thread and fires
a callback when the configured wake word is heard.

Two backends:
  1. openwakeword (preferred) — offline neural wake-word model.
  2. Simple keyword fallback — uses STT on short audio windows and
     checks for the wake phrase. Lower accuracy but zero extra deps.
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import Callable

from app.voice.audio import AudioCapture, SAMPLE_RATE

logger = logging.getLogger("nova.voice.wakeword")

# Seconds of audio collected before doing keyword check (fallback mode)
WINDOW_SECONDS = 2.0
WINDOW_BYTES = int(SAMPLE_RATE * 2 * WINDOW_SECONDS)  # int16 = 2 bytes


class WakeWordDetector:
    """
    Listens in background. Calls `on_detected` coroutine when the wake
    word is heard. Stops automatically until reset() is called to avoid
    re-triggering mid-command.
    """

    def __init__(
        self,
        wake_phrase: str,
        on_detected: Callable[[], None],
        audio: AudioCapture | None = None,
        device: int | None = None,
    ):
        self._phrase = wake_phrase.lower().strip()
        self._on_detected = on_detected
        self._audio = audio or AudioCapture(device=device)
        self._active = False
        self._thread: threading.Thread | None = None
        self._paused = False

    def start(self) -> None:
        self._active = True
        self._thread = threading.Thread(target=self._loop, daemon=True, name="wakeword")
        self._thread.start()
        logger.info("Wake-word listener started (phrase=%r)", self._phrase)

    def stop(self) -> None:
        self._active = False
        self._audio.stop()
        logger.info("Wake-word listener stopped.")

    def pause(self) -> None:
        """Pause while Nova is speaking or executing, to avoid false triggers."""
        self._paused = True

    def resume(self) -> None:
        self._paused = False
        self._audio.drain()

    def _loop(self) -> None:
        try:
            self._loop_openwakeword()
        except Exception as e:
            logger.info(f"openwakeword initialization failed ({e}), using fallback STT-based detection.")
            self._loop_fallback()

    def _loop_openwakeword(self) -> None:
        """
        Preferred backend. openwakeword loads a tiny neural model trained
        on the wake phrase. See https://github.com/dscripka/openWakeWord
        """
        from openwakeword.model import Model  # type: ignore[import]

        oww = Model(wakeword_models=[], inference_framework="onnx")
        self._audio.start()
        logger.info("Using openwakeword backend.")

        CHUNK = 1280  # 80 ms at 16 kHz
        buffer = b""
        while self._active:
            if self._paused:
                time.sleep(0.1)
                continue
            chunk = self._audio.read_chunk_sync(timeout=0.5)
            if chunk is None:
                continue
            buffer += chunk
            if len(buffer) >= CHUNK * 2:
                import numpy as np
                audio_np = (
                    np.frombuffer(buffer[: CHUNK * 2], dtype=np.int16)
                    .astype(np.float32)
                    / 32768.0
                )
                buffer = buffer[CHUNK * 2 :]
                pred = oww.predict(audio_np)
                for name, score in pred.items():
                    if score > 0.5:
                        logger.info("Wake word '%s' detected (score=%.2f)", name, score)
                        self._fire()
                        break

    def _loop_fallback(self) -> None:
        """
        Simple fallback: every WINDOW_SECONDS, transcribe and check if
        the audio contains the wake phrase.
        """
        try:
            from faster_whisper import WhisperModel  # type: ignore[import]
            import numpy as np

            import logging as sys_logging
            sys_logging.getLogger("faster_whisper").setLevel(sys_logging.WARNING)

            model = WhisperModel("tiny", device="cpu", compute_type="int8")
            logger.info("Fallback wake-word: tiny Whisper model loaded.")
        except ImportError:
            logger.warning(
                "Neither openwakeword nor faster-whisper is installed. "
                "Wake-word detection is disabled. Use the mic button instead."
            )
            return

        self._audio.start()
        buffer = b""
        while self._active:
            if self._paused:
                time.sleep(0.1)
                continue
            chunk = self._audio.read_chunk_sync(timeout=0.5)
            if chunk:
                buffer += chunk
            if len(buffer) >= WINDOW_BYTES:
                import math, struct
                samples = struct.unpack(f"{len(buffer)//2}h", buffer)
                rms = math.sqrt(sum(s * s for s in samples) / max(len(samples), 1))
                
                audio_np = (
                    np.frombuffer(buffer, dtype=np.int16).astype(np.float32) / 32768.0
                )
                buffer = b""
                
                if rms < 200:
                    continue  # Skip silent chunks to prevent Whisper hallucinating random phrases
                    
                try:
                    segments, _ = model.transcribe(audio_np, language="en", beam_size=1)
                    text = " ".join(s.text for s in segments).lower().strip()
                    if text:
                        logger.info("Wake-word STT heard: '%s'", text)
                        # Check if "nova" is anywhere in the text (forgiving match)
                        if "nova" in text or "nava" in text or "noba" in text:
                            logger.info("Wake phrase detected in fallback transcription.")
                            self._fire()
                except Exception as e:
                    logger.debug("Wake-word STT error: %s", e)

    def _fire(self) -> None:
        self._paused = True  # prevent re-trigger while executing
        try:
            self._on_detected()
        except Exception as e:
            logger.error("on_detected callback error: %s", e)
