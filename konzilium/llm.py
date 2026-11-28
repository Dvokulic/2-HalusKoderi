"""Tenký obal nad OpenAI-kompatibilným API (modely na Perune).

Nastavenie cez .env (pozri .env.example):
  LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
  voliteľne MODEL_DIAGNOSTIK, MODEL_DETEKTIV, MODEL_SKEPTIK, MODEL_ROZHODCA
  (rôzne modely v konzíliu = menej spoločnej zaujatosti)

Bez LLM_API_KEY beží MOCK režim: vracia vymyslené odpovede, aby sa dalo
vyvíjať UI a pipeline aj bez prístupu k modelom.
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

            self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def model_for(self, rola: str) -> str:
        return os.getenv(f"MODEL_{rola.upper()}", "").strip() or self.default_model

    def chat(self, rola: str, system: str, user: str, temperature: float = 0.3) -> str:
        if self.mock:
            return json.dumps(_mock_odpoved(rola, user), ensure_ascii=False)
        resp = self.client.chat.completions.create(
            model=self.model_for(rola),
            temperature=temperature,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        )
        return resp.choices[0].message.content or ""

    def json(self, rola: str, system: str, user: str, temperature: float = 0.3) -> dict:
        """Zavolá model a vráti JSON. Pri neplatnom JSON skúsi raz znova."""
        system = system + "\n\nOdpovedz IBA platným JSON objektom, bez textu okolo a bez ```."
        text = self.chat(rola, system, user, temperature)
        try:
            return parse_json(text)
        except ValueError:
            text = self.chat(rola, system, user + "\n\nPOZOR: predchádzajúca odpoveď nebola platný JSON. Vráť iba JSON.", 0.0)
            return parse_json(text)


def parse_json(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)  # reasoning modely
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start == -1:
        raise ValueError(f"V odpovedi nie je JSON: {text[:200]}")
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
    raise ValueError(f"Neukončený JSON: {text[:200]}")


# ---------------------------------------------------------------- mock režim

def _mock_odpoved(rola: str, user: str) -> dict:
    ids = re.findall(r"\[zdroj:([\w-]+)\]", user) or ["zdroj-1"]
    if rola == "diagnostik":
        return {
            "hypotezy": [
                {"id": "H1", "popis": "Zrejmá príčina (mock)", "pravdepodobnost": 0.6,
                 "potvrdi": "vysoké hodnoty v meraniach", "vyvrati": "normálne hodnoty"},
                {"id": "H2", "popis": "Skrytá príčina (mock)", "pravdepodobnost": 0.3,
                 "potvrdi": "súvislosť so zmenou", "vyvrati": "žiadna zmena"},
            ],
            "zdroje": ids[:2],
        }
    if rola == "detektiv":
        return {
            "fakty": [{"fakt": "Mock fakt z dát", "zdroj": ids[0]}],
            "prepojenia": ["Mock prepojenie medzi zdrojmi"],
            "nova_hypoteza": None,
        }
    if rola == "skeptik":
        return {
            "namietky": [{"hypoteza": "H1", "namietka": "Meranie tomu neodpovedá (mock)", "zdroj": ids[0]}],
            "vyvratene": ["H1"],
            "overit_zdroje": [],
            "hotovo": True,
        }
    if rola == "rozhodca":
        return {
            "pricina": "Skrytá príčina (mock)",
            "istota": 0.7,
            "retaz_dokazov": [{"krok": 1, "dokaz": "Mock dôkaz", "zdroj": ids[0]}],
            "zamietnute": [{"hypoteza": "Zrejmá príčina (mock)", "preco": "Vyvrátené meraním"}],
            "odporucanie": "Over meraním na mieste (mock)",
        }
    if rola == "baseline":
        return {"pricina": "Zrejmá príčina (mock)", "istota": 0.8, "zdovodnenie": "mock"}
    if rola == "sudca":
        return {"zhoda": False, "zdovodnenie": "mock"}
    return {}
