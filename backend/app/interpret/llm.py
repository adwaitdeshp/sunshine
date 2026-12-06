"""Optional LLM narrative hook.

The LLM never computes or infers positions: it receives the exact engine JSON
plus the rule-engine reading and is told to narrate only from them. Providers
are selected with SUNSHINE_LLM_PROVIDER = "anthropic" | "gemini" (unset = off).
SDKs are optional dependencies, imported only when a provider is used.
"""
from __future__ import annotations

import json
import os
from typing import Protocol

SYSTEM_PROMPT = """You are a classical Parashari Jyotish writer. You receive two JSON documents:
1. `kundli`: exact sidereal (Lahiri) positions, panchang, divisional charts, Vimshottari dasha and transits computed with Swiss Ephemeris.
2. `rules`: a rule-based Parashari reading derived from that kundli.

Write a warm, grounded narrative reading in Markdown with these headings: Personality & core nature; Current phase & timing; Career; Finance; Relationships; Health.
Rules:
- Use only placements present in the JSON. Never compute, estimate or invent a position, degree, nakshatra, dasha date or yoga.
- When you cite a placement, quote it as given (sign, house, degree, nakshatra).
- Stay consistent with the rule-based reading; you may add classical context and practical advice.
- Avoid fatalistic or medical/financial certainty; frame outcomes as tendencies.
- Keep it under 900 words."""


def _payload(kundli: dict, rules: dict) -> str:
    slim = dict(kundli)
    dasha = dict(slim["dasha"])
    # Keep the prompt small: only mahadashas with antardashas, no pratyantardashas.
    dasha["mahadashas"] = [
        {k: v for k, v in md.items() if k != "antardashas"}
        | {"antardashas": [{k: v for k, v in ad.items() if k != "pratyantardashas"}
                           for ad in md["antardashas"]] if md.get("active") else []}
        for md in dasha["mahadashas"]
    ]
    slim["dasha"] = dasha
    return json.dumps({"kundli": slim, "rules": rules}, ensure_ascii=False)


class NarrativeProvider(Protocol):
    name: str
    model: str

    def narrate(self, kundli: dict, rules: dict) -> str: ...


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str | None = None):
        import anthropic  # optional dependency
        self.model = model or os.environ.get("SUNSHINE_ANTHROPIC_MODEL", "claude-opus-5-5")
        self.client = anthropic.Anthropic()  # ANTHROPIC_API_KEY or `ant auth login`

    def narrate(self, kundli: dict, rules: dict) -> str:
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "medium"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": _payload(kundli, rules)}],
        )
        if response.stop_reason == "refusal":
            raise RuntimeError("The model declined to write this reading.")
        return "".join(b.text for b in response.content if b.type == "text").strip()


class GeminiProvider:
    name = "gemini"

    def __init__(self, model: str | None = None):
        from google import genai  # optional dependency: google-genai
        self.model = model or os.environ.get("SUNSHINE_GEMINI_MODEL", "gemini-2.5-pro")
        self.client = genai.Client()  # GEMINI_API_KEY

    def narrate(self, kundli: dict, rules: dict) -> str:
        from google.genai import types
        r = self.client.models.generate_content(
            model=self.model, contents=_payload(kundli, rules),
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT))
        return (r.text or "").strip()


PROVIDERS = {"anthropic": AnthropicProvider, "gemini": GeminiProvider}


def get_provider() -> NarrativeProvider | None:
    name = os.environ.get("SUNSHINE_LLM_PROVIDER", "").strip().lower()
    if not name:
        return None
    if name not in PROVIDERS:
        raise ValueError(f"Unknown SUNSHINE_LLM_PROVIDER {name!r}; use one of {sorted(PROVIDERS)}")
    return PROVIDERS[name]()
