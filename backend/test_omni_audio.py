import requests
import base64
import json
import os

api_key = os.environ["NVIDIA_API_KEY"]
url = "https://integrate.api.nvidia.com/v1/chat/completions"

# Create a tiny dummy wav file (just header)
import wave
import io
dummy_wav = io.BytesIO()
with wave.open(dummy_wav, 'wb') as wav_file:
    wav_file.setnchannels(1)
    wav_file.setsampwidth(2)
    wav_file.setframerate(16000)
    wav_file.writeframes(b'\x00' * 16000) # 1 second of silence

b64_audio = base64.b64encode(dummy_wav.getvalue()).decode('utf-8')

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

payload = {
    "model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "What do you hear?"},
                {
                    "type": "input_audio", 
                    "input_audio": {
                        "data": b64_audio,
                        "format": "wav"
                    }
                }
            ]
        }
    ],
    "max_tokens": 100
}

response = requests.post(url, headers=headers, json=payload)
print("Status:", response.status_code)
try:
    print("Response:", response.json())
except Exception as e:
    print("Response text could not be parsed as JSON. Text is:", response.text.encode('utf-8', 'ignore'))