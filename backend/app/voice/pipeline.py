"""
VoicePipeline — orchestrates the full voice loop (spec section 17):

  IDLE → wake word → LISTENING → STT → AgentCore → TTS → IDLE

State changes are broadcast over a WebSocket so the Electron UI can
reflect them in real-time (pulsing mic, thinking spinner, etc.).
"""
from __future__ import annotations

import asyncio
import logging
import time
from enum import Enum
from typing import Callable

from app.voice.audio import AudioCapture, SAMPLE_RATE

logger = logging.getLogger("nova.voice.pipeline")

# Silence detection: stop recording after this many consecutive silent frames.
SILENCE_THRESHOLD = 100       # RMS value below which audio is considered silent
SILENCE_WINDOW_S = 1.5        # seconds of silence before cutting off
SILENCE_BYTES = int(SAMPLE_RATE * 2 * SILENCE_WINDOW_S)
MAX_RECORD_SECONDS = 15.0     # hard cap on a single utterance


class VoiceState(str, Enum):
    IDLE = "idle"
    LISTENING = "listening"
    TRANSCRIBING = "transcribing"
    THINKING = "thinking"
    PLANNING = "planning"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    WAITING_CONFIRMATION = "waiting_confirmation"
    SPEAKING = "speaking"
    STOPPING = "stopping"
    ERROR = "error"
    COMPLETED = "completed"


class VoicePipeline:
    def __init__(
        self,
        stt,
        tts,
        agent,
        on_state_change: Callable[[VoiceState, str | None], None] | None = None,
        on_volume_change: Callable[[float], None] | None = None,
        wake_word: str = "hey nova",
        device: int | None = None,
    ):
        self._stt = stt
        self._tts = tts
        self._agent = agent
        self._on_state = on_state_change or (lambda s, t: None)
        self._on_volume_change = on_volume_change
        self._wake_word = wake_word
        self._audio = AudioCapture(device=device, on_volume=self._on_volume_change)
        self._state = VoiceState.IDLE
        self._tts_stop = asyncio.Event()
        self._running = False
        self._wakeword = None

    def _set_state(self, state: VoiceState, text: str | None = None) -> None:
        self._state = state
        logger.info("Voice state → %s  (%s)", state.value, text or "")
        self._on_state(state, text)

    async def start(self, use_wake_word: bool = True) -> None:
        """Start the pipeline (blocking coroutine, run as a background task)."""
        self._running = True
        self._audio.start()

        if use_wake_word:
            # Continuous conversation mode:
            # 1. Wait for wake word to start first conversation
            # 2. After that, keep listening continuously (no wake word needed between turns)
            from app.voice.wakeword import WakeWordDetector

            loop = asyncio.get_event_loop()
            self._wake_event = asyncio.Event()

            def _wake_cb():
                loop.call_soon_threadsafe(self._wake_event.set)

            self._wakeword = WakeWordDetector(
                wake_phrase=self._wake_word,
                on_detected=_wake_cb,
                audio=self._audio,
            )
            self._wakeword.start()
            self._set_state(VoiceState.IDLE, "Say 'Hey Nova' or click the orb to start...")

            # Wait for first wake word trigger
            while self._running and not self._wake_event.is_set():
                await asyncio.sleep(0.3)

            if not self._running:
                return

            # Now enter continuous conversation loop
            logger.info("Wake word detected! Entering continuous conversation mode...")
            if self._wakeword:
                self._wakeword.pause()  # Pause wake word during conversation
            await self._continuous_loop()
        else:
            # Push-to-talk: single utterance
            await self._handle_single()

    async def _continuous_loop(self) -> None:
        """Continuous conversation loop — listen → process → speak → listen again."""
        while self._running:
            # LISTEN
            self._set_state(VoiceState.LISTENING, "Listening... speak now!")
            logger.info("Listening... speak now!")
            self._audio.drain()  # Clear old audio
            audio_bytes = await self._record_utterance()

            if not self._running:
                break

            if not audio_bytes:
                logger.info("No audio captured, continuing to listen...")
                continue

            # TRANSCRIBE
            logger.info("Recorded %d bytes. Transcribing...", len(audio_bytes))
            self._set_state(VoiceState.TRANSCRIBING, "Transcribing...")
            text = await self._stt.transcribe(audio_bytes)

            if not text.strip():
                logger.info("Empty transcription, listening again...")
                continue

            # Check for stop commands
            lower = text.lower().strip()
            if lower in ("stop", "stop listening", "goodbye", "bye", "shut up", "quiet"):
                logger.info("Stop command detected: %r", text)
                await self._speak("Going quiet. Say Hey Nova when you need me.")
                # Re-enable wake word and go idle
                if self._wakeword:
                    self._wakeword.resume()
                self._wake_event.clear()
                self._set_state(VoiceState.IDLE, "Say 'Hey Nova' to start again...")
                # Wait for next wake word
                while self._running and not self._wake_event.is_set():
                    await asyncio.sleep(0.3)
                if not self._running:
                    break
                if self._wakeword:
                    self._wakeword.pause()
                continue

            logger.info(">>> Transcribed: %r", text)
            self._set_state(VoiceState.THINKING, text)

            # THINK
            logger.info("Sending to agent...")
            result = await self._agent.handle_request(text)
            logger.info(">>> Agent result: %s", result[:200] if result else "(empty)")

            # SPEAK
            await self._speak(result)

            # Loop back to LISTENING automatically!
            logger.info("Response complete. Listening again...")

        self._set_state(VoiceState.IDLE)

    async def _handle_single(self) -> None:
        """Single utterance round-trip (push-to-talk)."""
        self._set_state(VoiceState.LISTENING, "Listening... speak now!")
        logger.info("Recording... speak now!")
        self._audio.drain()
        audio_bytes = await self._record_utterance()

        if not audio_bytes:
            logger.info("No audio captured.")
            self._set_state(VoiceState.IDLE)
            return

        logger.info("Recorded %d bytes. Transcribing...", len(audio_bytes))
        self._set_state(VoiceState.TRANSCRIBING, "Transcribing...")
        text = await self._stt.transcribe(audio_bytes)

        if not text.strip():
            logger.info("Empty transcription.")
            self._set_state(VoiceState.IDLE)
            return

        logger.info(">>> Transcribed: %r", text)
        self._set_state(VoiceState.THINKING, text)

        logger.info("Sending to agent...")
        result = await self._agent.handle_request(text)
        logger.info(">>> Agent result: %s", result[:200] if result else "(empty)")

        await self._speak(result)
        self._set_state(VoiceState.IDLE)

    async def _handle_wake(self) -> None:
        """Trigger for push-to-talk from the API."""
        if self._state == VoiceState.LISTENING:
            logger.info("Already listening, ignoring.")
            return
        # If we're in continuous mode, the wake_event will handle it
        if hasattr(self, '_wake_event'):
            self._wake_event.set()
            return
        # Otherwise do a single round-trip
        await self._handle_single()

    async def _record_utterance(self) -> bytes:
        """
        Record audio until silence is detected or MAX_RECORD_SECONDS hit.
        Returns raw 16-bit PCM bytes.
        """
        import struct, math
        self._audio.drain()
        buffer = b""
        silence_buffer = b""
        start_time = time.monotonic()
        chunk_count = 0
        had_speech = False

        async for chunk in self._audio.read_chunks():
            elapsed = time.monotonic() - start_time
            if elapsed > MAX_RECORD_SECONDS:
                logger.info("Hit max recording time (%.1fs).", MAX_RECORD_SECONDS)
                break

            buffer += chunk
            chunk_count += 1
            # RMS-based silence detection
            samples = struct.unpack(f"{len(chunk)//2}h", chunk)
            rms = math.sqrt(sum(s * s for s in samples) / max(len(samples), 1))
            
            # Log every 10th chunk so the terminal shows mic activity
            if chunk_count % 10 == 0:
                logger.info("  🎙  RMS=%.0f  elapsed=%.1fs  buffer=%dKB  %s",
                            rms, elapsed, len(buffer)//1024,
                            "SPEECH" if rms >= SILENCE_THRESHOLD else "silent")
            
            if rms < SILENCE_THRESHOLD:
                silence_buffer += chunk
                if had_speech and len(silence_buffer) >= SILENCE_BYTES:
                    logger.info("Silence detected after speech, stopping recording.")
                    break
            else:
                had_speech = True
                silence_buffer = b""

        logger.info("Recording complete: %d chunks, %dKB, had_speech=%s", 
                     chunk_count, len(buffer)//1024, had_speech)
        return buffer

    async def _speak(self, text: str) -> None:
        if not text:
            return
        self._set_state(VoiceState.SPEAKING, text)
        self._tts_stop.clear()
        await self._tts.speak(text, stop_event=self._tts_stop)

    def interrupt_speech(self) -> None:
        """Emergency stop for TTS (spec section 19)."""
        self._tts_stop.set()
        self._tts.stop()
