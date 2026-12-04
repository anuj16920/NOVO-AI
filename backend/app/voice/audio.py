"""
Audio input pipeline (spec section 17).

Handles microphone capture and feeding audio chunks to the STT engine.
Uses sounddevice for cross-platform audio input. Designed so the
wake-word listener and the STT recorder share the same mic stream.
"""
from __future__ import annotations

import asyncio
import logging
import queue
import threading
from typing import Callable

logger = logging.getLogger("nova.voice.audio")

SAMPLE_RATE = 16000  # Hz — Whisper expects 16 kHz
CHANNELS = 1
CHUNK_SIZE = 1024  # frames per read


class AudioCapture:
    """
    Wraps sounddevice InputStream to deliver raw 16-bit PCM chunks
    through an asyncio-friendly async generator.
    """

    def __init__(self, sample_rate: int = SAMPLE_RATE, device: int | None = None, on_volume: Callable[[float], None] | None = None):
        self._sr = sample_rate
        self._device = device
        self._q: queue.Queue[bytes] = queue.Queue()
        self._stream = None
        self._running = False
        self._on_volume = on_volume
        self._frame_count = 0

    def _callback(self, indata, frames, time_info, status):
        if status:
            logger.warning("Audio capture status: %s", status)
        data = bytes(indata)
        self._q.put(data)
        
        if self._on_volume:
            self._frame_count += 1
            if self._frame_count % 3 == 0:  # ~every 90ms
                import struct, math
                samples = struct.unpack(f"{len(data)//2}h", data)
                rms = math.sqrt(sum(s * s for s in samples) / max(len(samples), 1))
                self._on_volume(rms)

    def start(self) -> None:
        if self._running and self._stream:
            logger.info("AudioCapture already started, skipping duplicate start().")
            return
        try:
            import sounddevice as sd  # type: ignore[import]
        except ImportError:
            raise RuntimeError(
                "sounddevice is not installed. Run: pip install sounddevice"
            )
        
        # Log all available audio devices so we can diagnose mic issues
        logger.info("=== Available Audio Devices ===")
        devices = sd.query_devices()
        for i, d in enumerate(devices):
            if d['max_input_channels'] > 0:
                marker = " <<<< DEFAULT" if i == sd.default.device[0] else ""
                logger.info("  [%d] %s (inputs=%d)%s", i, d['name'], d['max_input_channels'], marker)
        
        default_input = sd.default.device[0]
        chosen = self._device if self._device is not None else default_input
        logger.info("Using input device [%d]: %s", chosen, sd.query_devices(chosen)['name'])
        
        self._running = True
        self._stream = sd.RawInputStream(
            samplerate=self._sr,
            channels=CHANNELS,
            dtype="int16",
            blocksize=CHUNK_SIZE,
            device=chosen,
            callback=self._callback,
        )
        self._stream.start()
        logger.info("Microphone capture started (sr=%d Hz, device=%d)", self._sr, chosen)

    def stop(self) -> None:
        self._running = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        logger.info("Microphone capture stopped.")

    async def read_chunks(self):
        """Async generator yielding raw PCM bytes."""
        loop = asyncio.get_event_loop()
        while self._running:
            try:
                chunk = await loop.run_in_executor(None, lambda: self._q.get(timeout=0.1))
                yield chunk
            except Exception:
                await asyncio.sleep(0.01)

    def read_chunk_sync(self, timeout: float = 1.0) -> bytes | None:
        """Synchronous blocking read for use in wake-word thread."""
        try:
            return self._q.get(timeout=timeout)
        except queue.Empty:
            return None

    def drain(self) -> None:
        """Flush buffered audio (call between commands)."""
        while not self._q.empty():
            try:
                self._q.get_nowait()
            except queue.Empty:
                break
