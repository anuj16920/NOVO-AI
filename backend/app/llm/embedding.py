import aiohttp
import json
import logging
from typing import List

logger = logging.getLogger("nova.llm.embedding")

class EmbeddingProvider:
    def __init__(self, api_key: str):
        self._api_key = api_key
        self._url = "https://integrate.api.nvidia.com/v1/embeddings"
        self._model = "nvidia/nemotron-3-embed-1b"

    async def get_embedding(self, text: str) -> List[float]:
        """Fetch embedding for a single string using nemotron-3-embed-1b."""
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "input": [text],
            "model": self._model,
            "encoding_format": "float"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self._url, headers=headers, json=payload) as response:
                if response.status != 200:
                    err_text = await response.text()
                    logger.error("Embedding failed: %s", err_text)
                    raise RuntimeError(f"Embedding API failed: {response.status}")
                data = await response.json()
                return data["data"][0]["embedding"]
