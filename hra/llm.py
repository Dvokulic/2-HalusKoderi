"""Thin wrapper over an OpenAI-compatible API (models hosted on Perun).

Configured via .env (see .env.example):
  LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
  optionally MODEL_PACIENT, MODEL_TIM, MODEL_SUPER, MODEL_SUDCA, MODEL_OPTIMUM
  (different models per role = less shared bias)

Without LLM_API_KEY, llm.mock == True. Calling code then has its own
deterministic fallback logic, so the game is playable even without model access.
"""

from __future__ import annotations

import json
import os
import re

from dotenv import load_dotenv

load_dotenv()


class LLM:
    def __init__(self):
        self.base_url = os.getenv("LLM_BASE_URL", "").strip() or None
        self.api_key = os.getenv("LLM_API_KEY", "").strip()
        self.default_model = os.getenv("LLM_MODEL", "").strip()
        self.mock = not self.api_key
        if not self.mock:
            from openai import OpenAI

            self.client = OpenAI(base_url=self.base_url, api_key=self.api_key, timeout=90)

    def model_for(self, rola: str) -> str:
        return os.getenv(f"MODEL_{rola.upper()}", "").strip() or self.default_model

    def chat(self, rola: str, system: str, user: str, temperature: float = 0.3) -> str:
        if self.mock:
            raise RuntimeError("LLM is in mock mode - the caller must use its fallback logic.")
        posledna_chyba = None
        for _ in range(2):  # one retry on network error
            try:
                resp = self.client.chat.completions.create(
                    model=self.model_for(rola),
                    temperature=temperature,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                )
                return resp.choices[0].message.content or ""
            except Exception as e:  # noqa: BLE001
                posledna_chyba = e
        raise RuntimeError(f"Model call failed: {posledna_chyba}")

    def json(self, rola: str, system: str, user: str, temperature: float = 0.3) -> dict:
        """Calls the model and returns JSON. Retries once on invalid JSON."""
        system = system + "\n\nReply with ONLY a valid JSON object, no surrounding text and no ```."
        text = self.chat(rola, system, user, temperature)
        try:
            return parse_json(text)
        except ValueError:
            text = self.chat(rola, system, user + "\n\nNOTE: your previous reply was not valid JSON. Return JSON only.", 0.0)
            return parse_json(text)


def parse_json(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)  # reasoning models
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start == -1:
        raise ValueError(f"No JSON in the reply: {text[:200]}")
    hlbka = 0
    in_str = esc = False
    for i, ch in enumerate(text[start:], start):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            hlbka += 1
        elif ch == "}":
            hlbka -= 1
            if hlbka == 0:
                return json.loads(text[start : i + 1])
    raise ValueError(f"Unterminated JSON: {text[:200]}")
