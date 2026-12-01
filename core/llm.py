import json
import time
from groq import Groq
from pydantic import ValidationError
import streamlit as st

_client = None

def get_client():
    global _client
    if _client is None:
        _client = Groq(api_key=st.secrets["GROQ_API_KEY"])
    return _client

def generate_text(prompt: str, model: str = "openai/gpt-oss-120b",
                  max_tokens: int = 700, retries: int = 3) -> str:
    """Plain text generation with exponential backoff on rate limits."""
    client = get_client()
    for attempt in range(retries):
        try:
            resp = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=model,
                temperature=0.1,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content
        except Exception as e:
            if "429" in str(e) or "rate" in str(e).lower():
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError("LLM call failed after retries (rate limit).")

def generate_json(prompt: str, schema_cls, model: str = "openai/gpt-oss-120b",
                  max_tokens: int = 900, retries: int = 3):
    """
    Structured generation: forces JSON, validates against Pydantic schema,
    retries once with the validation error appended (self-correction loop).
    """
    client = get_client()
    last_error = None
    for attempt in range(retries):
        try:
            resp = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=model,
                temperature=0.1,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
            raw = resp.choices[0].message.content
            return schema_cls.model_validate_json(raw)
        except (ValidationError, json.JSONDecodeError) as e:
            last_error = str(e)
            prompt = (
                prompt
                + f"\n\nYour previous output failed validation with: {last_error}"
                  "\nReturn ONLY valid JSON matching the schema."
            )
        except Exception as e:
            if "400" in str(e) or "json_validate_failed" in str(e):
                last_error = str(e)
                time.sleep(1)
                continue
            if "429" in str(e) or "rate" in str(e).lower():
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError(f"Structured generation failed after retries: {last_error}")