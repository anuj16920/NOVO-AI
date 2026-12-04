#!/usr/bin/env python3
"""
Local Voice Agent - Fully Offline, Zero Downloads
Whisper STT + Piper TTS (CLI) + Rule-based Intent Parser (no LLM needed)
Uses only what's already installed: faster-whisper, sounddevice, numpy, stdlib
"""

import asyncio
import logging
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional, Callable, Awaitable

import numpy as np
import sounddevice as sd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("local_voice_agent")

# ============================================================
# CONFIGURATION
# ============================================================
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SIZE = 1024
SILENCE_THRESHOLD = 150
SILENCE_DURATION = 1.5
MAX_RECORD_SECONDS = 15
WAKE_WORD = "hey nova"

WHISPER_MODEL = "base"  # tiny, base, small, medium, large-v3
PIPER_VOICE = "en_US-lessac-medium"  # Assumes piper CLI + model in PATH

# ============================================================
# AUDIO CAPTURE
# ============================================================
class AudioCapture:
    def __init__(self, device: Optional[int] = None):
        self.device = device
        self.stream = None
        self.queue = asyncio.Queue()
        self.running = False
        
    def _callback(self, indata, frames, time_info, status):
        if status:
            logger.warning(f"Audio status: {status}")
        self.queue.put_nowait(bytes(indata))
        
    def start(self):
        self.running = True
        self.stream = sd.RawInputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="int16",
            blocksize=CHUNK_SIZE,
            device=self.device,
            callback=self._callback,
        )
        self.stream.start()
        logger.info(f"Microphone started (device={self.device or 'default'})")
        
    def stop(self):
        self.running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
        logger.info("Microphone stopped")
        
    async def read_chunks(self):
        while self.running:
            try:
                chunk = await asyncio.wait_for(self.queue.get(), timeout=0.1)
                yield chunk
            except asyncio.TimeoutError:
                await asyncio.sleep(0.01)

# ============================================================
# WHISPER STT (local, uses faster-whisper already installed)
# ============================================================
class WhisperSTT:
    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self.model = None
        
    def _load(self):
        if self.model is not None:
            return
        from faster_whisper import WhisperModel
        logger.info(f"Loading Whisper {self.model_size}...")
        self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
        logger.info("Whisper loaded")
        
    async def transcribe(self, audio_bytes: bytes) -> str:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._transcribe_sync, audio_bytes)
        
    def _transcribe_sync(self, audio_bytes: bytes) -> str:
        self._load()
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        segments, _ = self.model.transcribe(audio_np, language="en", beam_size=5)
        return " ".join(seg.text.strip() for seg in segments).strip()

# ============================================================
# PIPER TTS (uses CLI - no Python package needed)
# ============================================================
class PiperTTS:
    def __init__(self, voice: str = "en_US-lessac-medium"):
        self.voice = voice
        
    async def speak(self, text: str) -> None:
        if not text.strip():
            return
        logger.info(f"Speaking: {text[:80]}...")
        
        try:
            await self._speak_cli(text)
        except FileNotFoundError:
            logger.error("Piper CLI not found. Install from https://github.com/rhasspy/piper/releases")
            logger.error("Or use Windows built-in TTS fallback...")
            await self._speak_windows_fallback(text)
            
    async def _speak_cli(self, text: str) -> None:
        """Use piper command line with direct audio output"""
        proc = await asyncio.create_subprocess_exec(
            "piper",
            "--model", self.voice,
            "--output_raw",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await proc.communicate(input=text.encode())
        await self._play_raw_audio(stdout)
        
    async def _play_raw_audio(self, raw_audio: bytes) -> None:
        """Play 16-bit mono PCM audio via sounddevice"""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._play_sync, raw_audio)
        
    def _play_sync(self, raw_audio: bytes) -> None:
        audio_np = np.frombuffer(raw_audio, dtype=np.int16)
        sd.play(audio_np, samplerate=22050)
        sd.wait()
        
    async def _speak_windows_fallback(self, text: str) -> None:
        """Windows built-in TTS via PowerShell (always available)"""
        if sys.platform != "win32":
            logger.error("No TTS available on this platform")
            return
            
        # Escape for PowerShell
        escaped = text.replace("'", "''").replace('"', '""')
        ps_cmd = f'Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Speak("{escaped}")'
        
        proc = await asyncio.create_subprocess_exec(
            "powershell", "-WindowStyle", "Hidden", "-Command", ps_cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()

# ============================================================
# RULE-BASED INTENT PARSER (Zero dependencies, no LLM)
# ============================================================
class IntentParser:
    """
    Simple pattern-based intent recognition.
    Maps natural language → tool calls without any ML model.
    """
    
    def __init__(self):
        self.patterns = [
            # File operations
            (r"(list|show|what'?s in|files in|directory|folder)\s+(.+)", "list_files", lambda m: {"path": m.group(2).strip()}),
            (r"(create|make)\s+(a\s+)?(folder|directory)\s+(.+)", "create_dir", lambda m: {"path": m.group(4).strip()}),
            (r"(delete|remove)\s+(file|folder|directory)\s+(.+)", "delete_path", lambda m: {"path": m.group(3).strip()}),
            
            # Commands
            (r"(run|execute|do)\s+(.+)", "run_command", lambda m: {"cmd": m.group(2).strip()}),
            (r"(open|launch|start)\s+(.+)", "open_app", lambda m: {"app": m.group(2).strip()}),
            
            # System info
            (r"(what time|current time|time is it)", "get_time", lambda m: {}),
            (r"(system info|specs|hardware)", "system_info", lambda m: {}),
            
            # Help
            (r"(help|what can you do|commands)", "help", lambda m: {}),
        ]
        
    def parse(self, text: str) -> tuple[str, dict]:
        """Returns (intent, args) or ('chat', {'text': text})"""
        text = text.lower().strip()
        
        for pattern, intent, extractor in self.patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return intent, extractor(match)
                
        # Default: treat as chat/conversation
        return "chat", {"text": text}

# ============================================================
# TOOLS (Basic Computer Control)
# ============================================================
class Tools:
    @staticmethod
    async def run_command(cmd: str, cwd: str = None) -> dict:
        try:
            # Use shell=True for Windows built-ins like dir, cd
            proc = await asyncio.create_subprocess_shell(
                cmd,
                cwd=cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()
            return {
                "success": proc.returncode == 0,
                "stdout": stdout.decode().strip(),
                "stderr": stderr.decode().strip(),
                "exit_code": proc.returncode
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    @staticmethod
    async def list_files(path: str = ".") -> dict:
        try:
            p = Path(path).expanduser().resolve()
            if not p.exists():
                return {"success": False, "error": f"Path not found: {p}"}
            files = [f.name + ("/" if f.is_dir() else "") for f in p.iterdir()]
            return {"success": True, "files": files, "path": str(p)}
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    @staticmethod
    async def create_dir(path: str) -> dict:
        try:
            p = Path(path).expanduser().resolve()
            p.mkdir(parents=True, exist_ok=True)
            return {"success": True, "message": f"Created {p}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    @staticmethod
    async def delete_path(path: str) -> dict:
        try:
            p = Path(path).expanduser().resolve()
            if not p.exists():
                return {"success": False, "error": f"Not found: {p}"}
            if p.is_dir():
                import shutil
                shutil.rmtree(p)
            else:
                p.unlink()
            return {"success": True, "message": f"Deleted {p}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    @staticmethod
    async def open_app(app: str) -> dict:
        try:
            if sys.platform == "win32":
                subprocess.Popen(["cmd", "/c", "start", "", app], shell=False)
            else:
                subprocess.Popen([app])
            return {"success": True, "message": f"Opened {app}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    @staticmethod
    async def get_time() -> dict:
        from datetime import datetime
        return {"success": True, "time": datetime.now().strftime("%I:%M %p")}
        
    @staticmethod
    async def system_info() -> dict:
        import platform, psutil
        cpu = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory()
        return {
            "success": True,
            "os": f"{platform.system()} {platform.release()}",
            "cpu_percent": cpu,
            "ram_gb": f"{mem.used/1e9:.1f}/{mem.total/1e9:.1f} GB"
        }

# ============================================================
# RESPONSE GENERATOR (Templates, no LLM)
# ============================================================
class ResponseGenerator:
    """Generates natural language responses from tool results"""
    
    @staticmethod
    def generate(intent: str, args: dict, result: dict) -> str:
        if not result.get("success"):
            return f"Sorry, that didn't work: {result.get('error', 'unknown error')}"
            
        responses = {
            "list_files": lambda: f"Found {len(result['files'])} items in {result['path']}: {', '.join(result['files'][:10])}{'...' if len(result['files']) > 10 else ''}",
            "create_dir": lambda: f"Created folder at {args['path']}",
            "delete_path": lambda: f"Deleted {args['path']}",
            "run_command": lambda: result['stdout'][:200] if result['stdout'] else "Command completed (no output)",
            "open_app": lambda: f"Opened {args['app']}",
            "get_time": lambda: f"It's {result['time']}",
            "system_info": lambda: f"Running {result['os']}, CPU at {result['cpu_percent']}%, RAM {result['ram_gb']}",
            "help": lambda: "I can: list files, run commands, open apps, tell time, show system info. Just say what you need.",
            "chat": lambda: "I'm a simple voice assistant. Try saying 'list files in downloads' or 'open notepad'.",
        }
        
        return responses.get(intent, lambda: "Done.")()

# ============================================================
# VOICE AGENT MAIN LOOP
# ============================================================
class LocalVoiceAgent:
    def __init__(self):
        self.audio = AudioCapture()
        self.stt = WhisperSTT(WHISPER_MODEL)
        self.tts = PiperTTS(PIPER_VOICE)
        self.parser = IntentParser()
        self.tools = Tools()
        self.responder = ResponseGenerator()
        self.running = False
        
    def _rms(self, chunk: bytes) -> float:
        samples = np.frombuffer(chunk, dtype=np.int16).astype(np.float32)
        return np.sqrt(np.mean(samples ** 2)) if len(samples) > 0 else 0

    async def record_utterance(self) -> bytes:
        logger.info("🎤 Listening...")
        buffer = b""
        silence_buffer = b""
        silence_bytes = int(SAMPLE_RATE * 2 * SILENCE_DURATION)
        start_time = time.time()
        had_speech = False
        
        async for chunk in self.audio.read_chunks():
            if time.time() - start_time > MAX_RECORD_SECONDS:
                logger.info("Max recording time reached")
                break
                
            buffer += chunk
            rms = self._rms(chunk)
            
            if rms < SILENCE_THRESHOLD:
                silence_buffer += chunk
                if had_speech and len(silence_buffer) >= silence_bytes:
                    logger.info("Silence detected, stopping")
                    break
            else:
                had_speech = True
                silence_buffer = b""
                
        logger.info(f"Recorded {len(buffer)//1024}KB")
        return buffer

    async def process_command(self, text: str) -> str:
        """Parse intent → execute tool → generate response"""
        intent, args = self.parser.parse(text)
        logger.info(f"🧠 Intent: {intent}, Args: {args}")
        
        # Execute tool
        tool_method = getattr(self.tools, intent, None)
        if tool_method:
            result = await tool_method(**args)
        else:
            result = {"success": True, "message": "I heard you, but I don't know how to do that yet."}
            
        # Generate response
        response = self.responder.generate(intent, args, result)
        return response

    async def run(self):
        """Main voice loop"""
        self.running = True
        self.audio.start()
        
        # Greeting
        await self.tts.speak("Nova ready. Say hey nova to start.")
        
        try:
            while self.running:
                # Record utterance
                audio = await self.record_utterance()
                
                if not audio or len(audio) < SAMPLE_RATE * 2:
                    continue
                    
                # Transcribe
                logger.info("🔄 Transcribing...")
                text = await self.stt.transcribe(audio)
                
                if not text.strip():
                    continue
                    
                logger.info(f"📝 You said: {text}")
                
                # Check for wake word
                if WAKE_WORD not in text.lower():
                    logger.info("Wake word not detected, waiting...")
                    continue
                    
                # Remove wake word
                text = text.lower().replace(WAKE_WORD, "").strip()
                if not text:
                    await self.tts.speak("Yes?")
                    continue
                    
                # Check for exit
                if any(w in text.lower() for w in ["stop", "exit", "goodbye", "bye", "shut up"]):
                    await self.tts.speak("Goodbye!")
                    break
                    
                # Process command
                logger.info("🤔 Processing...")
                response = await self.process_command(text)
                
                # Speak response
                logger.info(f"💬 Response: {response[:80]}...")
                await self.tts.speak(response)
                
        except KeyboardInterrupt:
            logger.info("Interrupted")
        finally:
            self.audio.stop()
            await self.tts.speak("Shutting down.")

# ============================================================
# ENTRY POINT
# ============================================================
async def main():
    print("""
+==============================================================+
|     LOCAL VOICE AGENT - ZERO DOWNLOADS, FULLY OFFLINE        |
|  Whisper STT + Piper TTS (CLI) + Rule-based Intent Parser    |
+==============================================================+

Requirements (already installed):
  - faster-whisper (STT)
  - sounddevice + numpy (audio)
  - piper CLI in PATH (TTS) - or uses Windows built-in TTS

No Ollama, no llama.cpp, no external models, no API keys.

Commands to try:
  "Hey Nova, list files in downloads"
  "Hey Nova, run dir"
  "Hey Nova, open notepad"
  "Hey Nova, what time is it"
  "Hey Nova, system info"
  "Hey Nova, stop"

Press Ctrl+C to exit.
""")
    
    agent = LocalVoiceAgent()
    await agent.run()

if __name__ == "__main__":
    asyncio.run(main())