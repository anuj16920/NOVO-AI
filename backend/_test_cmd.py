"""Quick end-to-end test: send a command to the running backend."""
import requests
import json

resp = requests.post(
    "http://127.0.0.1:8787/command",
    json={"text": "what time is it"},
    timeout=60,
)
print(f"Status: {resp.status_code}")
print(f"Response: {json.dumps(resp.json(), indent=2)}")