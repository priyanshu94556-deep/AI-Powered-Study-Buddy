"""
Quick check that your NVIDIA API key works.
Put NVIDIA_API_KEY in .env first, then run:  python test_nvidia.py
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("NVIDIA_API_KEY", "").strip()
if not api_key or api_key == "your_nvidia_api_key_here":
    raise SystemExit(
        "NVIDIA_API_KEY not found. Copy .env.example to .env and paste your key there."
    )

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key,
)
response = client.chat.completions.create(
    model=os.getenv("NVIDIA_MODEL", "openai/gpt-oss-120b"),
    messages=[{"role": "user", "content": "Reply with only: Hello!"}],
    temperature=0.2,
    max_tokens=200,
)

print(response.choices[0].message.content)
