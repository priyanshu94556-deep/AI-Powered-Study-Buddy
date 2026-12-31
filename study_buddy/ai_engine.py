"""
NVIDIA NIM API wrapper.

The API key is read from the environment, never hard-coded:
put NVIDIA_API_KEY=... in a .env file next to app.py
(copy .env.example to .env and paste the key you generated
on the NVIDIA API Catalog / build.nvidia.com).
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
# Free-tier NVIDIA API Catalog models. The old openai/gpt-oss-20b model
# reached end of life on NVIDIA, so gpt-oss-120b is the default now.
# If a model is retired later, ask() automatically tries the next one.
DEFAULT_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODELS = [
    "deepseek-ai/deepseek-v4-flash",
    "nvidia/nemotron-3.5-lightning-30b-a3b",
]

_client = None


def _secret(name: str) -> str:
    """Read a value from the environment, or from Streamlit secrets
    when the app is deployed on Streamlit Community Cloud."""
    value = os.getenv(name, "").strip()
    if value:
        return value
    try:
        import streamlit as st

        return str(st.secrets.get(name, "")).strip()
    except Exception:
        return ""


def _api_key() -> str:
    return _secret("NVIDIA_API_KEY") or _secret("NVIDIA_NIM_API_KEY")


def get_client() -> OpenAI:
    global _client
    if _client is None:
        key = _api_key()
        if not key or key == "your_nvidia_api_key_here":
            raise EnvironmentError(
                "NVIDIA API key not found. Copy .env.example to .env and set "
                "NVIDIA_API_KEY to the key from your NVIDIA account, then restart the app."
            )
        _client = OpenAI(base_url=NVIDIA_BASE_URL, api_key=key)
    return _client


def ask(prompt: str, system: str = "You are a helpful study assistant for students.") -> str:
    """Send one prompt to NVIDIA NIM and return the reply text."""
    client = get_client()
    chosen = _secret("NVIDIA_MODEL")
    models = [chosen] if chosen else [DEFAULT_MODEL, *FALLBACK_MODELS]
    last_error = None
    for model in models:
        try:
            extra = {}
            if model.startswith("openai/gpt-oss"):
                # Reasoning models: keep thinking short so the actual
                # answer is not cut off or replaced by reasoning text.
                extra["reasoning_effort"] = "low"
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.4,
                max_tokens=4096,
                **extra,
            )
            content = response.choices[0].message.content
            return (content or "").strip()
        except Exception as exc:
            last_error = exc
            status = getattr(exc, "status_code", None)
            # 410 = model retired, 404 = model not found: try the next free model.
            if status in (404, 410) and model != models[-1]:
                continue
            raise
    raise last_error


def friendly_error(exc: Exception) -> str:
    """Turn an exception into a short message a student can act on."""
    text = str(exc)
    low = text.lower()
    if isinstance(exc, EnvironmentError):
        return text
    if isinstance(exc, ValueError):
        return (
            "The AI reply was not in the expected format. "
            "Please press Generate again - it usually works on the next try."
        )
    if "401" in text or "unauthorized" in low or "invalid api key" in low:
        return (
            "The NVIDIA API key was rejected. Check NVIDIA_API_KEY in your .env file "
            "and make sure the key is active on your NVIDIA account."
        )
    if "410" in text or "end of life" in low:
        return (
            "That NVIDIA model has been retired. Remove NVIDIA_MODEL from your .env "
            "file (or set a current model from build.nvidia.com) and try again."
        )
    if "429" in text or "rate limit" in low or "too many requests" in low:
        return "The NVIDIA API rate limit was reached. Wait a minute and try again."
    if "timeout" in low or "timed out" in low:
        return "The request timed out. Check your internet connection and try again."
    if "connection" in low or "network" in low:
        return "Could not reach the NVIDIA API. Check your internet connection and try again."
    return f"Something went wrong while contacting the AI service: {text}"


# ---------------------------------------------------------------------------
# Robust JSON handling for quiz / flashcard generation.
# AI models sometimes wrap JSON in markdown, add explanation text, use
# smart quotes, leave trailing commas, or get cut off mid-reply.
# ask_json() cleans and repairs those replies, and retries once with a
# stricter prompt before giving up.
# ---------------------------------------------------------------------------
import json
import re


def _repair_json(text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    cleaned = re.sub(r"```(?:json)?", "", cleaned)
    cleaned = (
        cleaned.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
    )
    start = cleaned.find("{")
    if start == -1:
        raise ValueError("no JSON object in reply")
    cleaned = cleaned[start:]

    # Escape literal newlines/tabs inside strings and track open brackets.
    out = []
    stack = []
    in_string = False
    escaped = False
    for ch in cleaned:
        if in_string:
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\":
                out.append(ch)
                escaped = True
            elif ch == '"':
                out.append(ch)
                in_string = False
            elif ch == "\n":
                out.append("\\n")
            elif ch == "\r":
                continue
            elif ch == "\t":
                out.append("\\t")
            else:
                out.append(ch)
        else:
            if ch == '"':
                in_string = True
                out.append(ch)
            elif ch in "{[":
                stack.append(ch)
                out.append(ch)
            elif ch in "}]":
                if stack:
                    stack.pop()
                out.append(ch)
                if not stack:
                    break  # end of the JSON object; ignore anything after
            else:
                out.append(ch)
    if in_string:
        out.append('"')
    while stack:
        out.append("}" if stack.pop() == "{" else "]")
    repaired = "".join(out)
    repaired = re.sub(r",\s*([}\]])", r"\1", repaired)  # trailing commas
    return repaired


def parse_json_reply(text: str) -> dict:
    """Parse an AI reply that should contain one JSON object."""
    try:
        return json.loads(_repair_json(text))
    except Exception:
        # Last resort: first {...} block that parses.
        decoder = json.JSONDecoder()
        for match in re.finditer(r"\{", text):
            try:
                data, _ = decoder.raw_decode(text[match.start():])
                if isinstance(data, dict):
                    return data
            except Exception:
                continue
        raise ValueError("The AI reply was not in the expected format.")


def ask_json(prompt: str) -> dict:
    """Ask the AI for JSON, repairing the reply and retrying once if needed."""
    system = (
        "You reply with ONLY valid JSON. No markdown, no code fences, "
        "no explanation before or after the JSON."
    )
    first_reply = ask(prompt, system=system)
    try:
        return parse_json_reply(first_reply)
    except ValueError:
        print("[AI Study Buddy] JSON parse failed, retrying. Reply was:")
        print(first_reply[:500])
        retry_prompt = (
            prompt
            + "\n\nIMPORTANT: Your previous reply was not valid JSON. "
            "Reply again with ONLY the JSON object. Keep every text value "
            "short, use double quotes, and do not add any other text."
        )
        return parse_json_reply(ask(retry_prompt, system=system))
