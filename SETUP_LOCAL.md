# Local Voice Agent - Setup Guide

A fully offline voice agent using **Whisper STT + Piper/Kokoro TTS + Ollama LLM**.

## Prerequisites

### 1. Python Dependencies
```bash
pip install -r requirements_local.txt
```

### 2. Ollama (Local LLM)
```bash
# Install Ollama: https://ollama.ai
# Windows: Download installer from ollama.ai
# Linux: curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model (choose one):
ollama pull llama3.2:3b        # Fast, good quality (3B params)
ollama pull llama3.1:8b        # Better quality (8B params)
ollama pull phi3:3.8b          # Microsoft's small model
ollama pull gemma2:2b          # Google's tiny model

# Start Ollama server (keep running in background):
ollama serve
```

### 3. Piper TTS (Option 1 - Recommended)
```bash
# Option A: Use CLI (faster, more reliable)
# Download from: https://github.com/rhasspy/piper/releases
# Windows: piper_windows_amd64.zip
# Linux: piper_linux_x86_64.tar.gz

# Extract and add to PATH, or place piper.exe in project folder

# Download a voice model:
piper --model en_US-lessac-medium --download-dir .

# Or download manually from: https://huggingface.co/rhasspy/piper-voices
# Recommended voices:
# - en_US-lessac-medium (male, clear)
# - en_US-amy-medium (female, natural)
# - en_GB-northern_english_male-medium (British)
```

```bash
# Option B: Python API (slower, no CLI needed)
pip install piper-tts
# Models auto-download on first use
```

### 4. Kokoro TTS (Option 2 - Alternative)
```bash
pip install kokoro-onnx
# Download model from: https://github.com/nazdridoy/kokoro-onnx/releases
# Place kokoro-v1.0.onnx and voices.json in project folder
```

### 5. Audio (Windows)
```bash
# If sounddevice fails, install PortAudio:
# Windows: Usually works out of the box
# Linux: sudo apt install portaudio19-dev
# macOS: brew install portaudio
```

## Configuration

Edit `local_voice_agent.py` to customize:

```python
# Model settings
WHISPER_MODEL = "base"        # tiny, base, small, medium, large-v3
PIPER_VOICE = "en_US-lessac-medium"  # Your downloaded .onnx model
OLLAMA_MODEL = "llama3.2:3b"  # Must match pulled model name
WAKE_WORD = "hey nova"        # Change wake phrase

# Audio settings
SILENCE_THRESHOLD = 150       # Adjust for your mic sensitivity
SILENCE_DURATION = 1.5        # Seconds of silence before stopping
```

## Running

```bash
# Terminal 1: Start Ollama (if not running as service)
ollama serve

# Terminal 2: Run the agent
python local_voice_agent.py
```

## Usage

1. **Start**: Say "Hey Nova" - you'll hear a confirmation
2. **Commands**: Speak naturally after wake word:
   - "Hey Nova, list files in downloads"
   - "Hey Nova, open notepad"
   - "Hey Nova, run python --version"
   - "Hey Nova, what time is it"
3. **Stop**: Say "Hey Nova, stop" or "Hey Nova, goodbye"
4. **Exit**: Ctrl+C in terminal

## Troubleshooting

### "No module named piper"
- Use CLI version instead (Option A above)
- Or: `pip install piper-tts`

### "Ollama connection refused"
- Ensure `ollama serve` is running
- Check `http://localhost:11434` in browser

### Microphone not working
- Check device index: Run `python -c "import sounddevice as sd; print(sd.query_devices())"`
- Set `device=X` in `AudioCapture(device=X)`

### Whisper too slow
- Use smaller model: `WHISPER_MODEL = "tiny"` or `"base"`
- Enable GPU: `device="cuda"` in WhisperModel (requires CUDA)

### TTS not playing
- Windows: Ensure `playsound` works or use PowerShell fallback
- Linux: `sudo apt install libasound2-dev`
- Check sample rate matches (Piper: 22050Hz, Kokoro: 24000Hz)

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Microphone │────▶│   Whisper   │────▶│   Ollama    │
│  (sounddev) │     │   (STT)     │     │   (LLM)     │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                               │
                    ┌─────────────┐     ┌──────▼──────┐
                    │   Piper/    │◀────│   Tools     │
                    │   Kokoro    │     │ (cmd, files,│
                    │   (TTS)     │     │  apps)      │
                    └─────────────┘     └─────────────┘
```

## Extending

Add new tools in the `Tools` class and register them in `tool_defs` in `process_command()`:

```python
@staticmethod
async def my_new_tool(param: str) -> dict:
    # Your implementation
    return {"success": True, "result": "..."}

# Add to tool_defs list:
{
    "type": "function",
    "function": {
        "name": "my_new_tool",
        "description": "What this tool does",
        "parameters": {
            "type": "object",
            "properties": {
                "param": {"type": "string", "description": "Parameter description"}
            },
            "required": ["param"]
        }
    }
}
```

## License

MIT - Use freely for personal projects.