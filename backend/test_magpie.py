import os
import asyncio
from openai import AsyncOpenAI

async def test_tts():
    client = AsyncOpenAI(
        api_key=os.environ["NVIDIA_API_KEY"],
        base_url="https://integrate.api.nvidia.com/v1"
    )
    
    try:
        print("Requesting TTS...")
        response = await client.audio.speech.create(
            model="nvidia/magpie-tts-zeroshot",
            voice="default",
            input="Hello, I am Nova."
        )
        print("Success! Response object:", response)
    except Exception as e:
        print("TTS Failed:", e)

if __name__ == "__main__":
    asyncio.run(test_tts())
