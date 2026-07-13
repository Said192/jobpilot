"""Tiny LLM abstraction: OpenAI or Gemini if a key exists, else None.

Every caller must handle complete(...) returning None and fall back to a
template. The core product works with zero paid keys.
"""
from __future__ import annotations

import logging

from backend.config import get_settings

logger = logging.getLogger(__name__)


def provider_available() -> str | None:
    s = get_settings()
    if s.llm_provider == "none":
        return None
    if s.llm_provider in ("openai", "auto") and s.openai_api_key:
        return "openai"
    if s.llm_provider in ("gemini", "auto") and s.gemini_api_key:
        return "gemini"
    return None


def complete(prompt: str, system: str = "", max_tokens: int = 1200) -> str | None:
    """Return LLM text, or None if no provider / any failure."""
    provider = provider_available()
    if provider is None:
        return None
    s = get_settings()
    try:
        if provider == "openai":
            from openai import OpenAI
            client = OpenAI(api_key=s.openai_api_key)
            messages = ([{"role": "system", "content": system}] if system else []) + [
                {"role": "user", "content": prompt}]
            resp = client.chat.completions.create(
                model="gpt-4o-mini", messages=messages, max_tokens=max_tokens)
            return resp.choices[0].message.content
        if provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=s.gemini_api_key)
            model = genai.GenerativeModel("gemini-1.5-flash", system_instruction=system or None)
            return model.generate_content(prompt).text
    except Exception as exc:  # noqa: BLE001
        logger.warning("LLM call failed (%s): %s", provider, exc)
    return None
