"""
Gemini pipeline.

Sends the JD to gemini-1.5-flash with a structured prompt that returns JSON.
Uses a module-level GenerativeModel instance (created once on first call) so
the SDK connection is reused across requests.
"""

import json
import os
import re

import google.generativeai as genai

_model: genai.GenerativeModel | None = None


def _get_model() -> genai.GenerativeModel:
    global _model
    if _model is None:
        genai.configure(api_key=os.environ["GEMINI_API_KEY"])
        _model = genai.GenerativeModel(
            model_name="gemini-2.0-flash-lite",
            system_instruction=SYSTEM_PROMPT,
        )
    return _model


SYSTEM_PROMPT = """You are an expert DEI analyst specializing in identifying bias in tech job descriptions.
You evaluate job descriptions across five bias dimensions and return structured JSON.

Your analysis must be calibrated:
- Score 0–3: Minimal or no evidence of this bias type
- Score 4–6: Moderate evidence, present but not extreme
- Score 7–10: Strong evidence, clearly exclusionary

Always return valid JSON. No markdown fences, no commentary outside the JSON object."""

USER_PROMPT_TEMPLATE = """Analyze the following job description for bias. Return ONLY a JSON object with this exact shape:

{{
  "category_scores": {{
    "credential_inflation": {{
      "score": <0-10>,
      "signals": ["exact phrase 1", "exact phrase 2"]
    }},
    "exclusionary_language": {{
      "score": <0-10>,
      "signals": ["exact phrase 1"]
    }},
    "socioeconomic_gatekeeping": {{
      "score": <0-10>,
      "signals": ["exact phrase 1"]
    }},
    "gendered_language": {{
      "score": <0-10>,
      "signals": ["exact phrase 1"]
    }},
    "hidden_qualifiers": {{
      "score": <0-10>,
      "signals": ["exact phrase 1"]
    }}
  }},
  "you_actually_qualify": "<2–4 sentence reframe. Tell the candidate what this job REALLY requires vs what sounds required. Be specific and empowering. Focus on transferable skills.>",
  "most_egregious_signal": "<single most exclusionary phrase or requirement, quoted from the JD, with a brief explanation of why it's harmful>",
  "confidence": <0.0–1.0 float, how confident you are in this analysis>
}}

Bias category definitions:
- credential_inflation: Unnecessary elite university requirements, GPA thresholds, "rockstar/ninja" language, "top 1%" framing
- exclusionary_language: Words that signal hostile culture (aggressive, relentless, dominant, high-pressure, thick-skinned)
- socioeconomic_gatekeeping: No visa sponsorship, relocation required, unpaid experience, FAANG/elite employer preference
- gendered_language: Masculine-coded words per Gaucher et al. (2011) that discourage women from applying
- hidden_qualifiers: Requirements framed as mandatory that are actually nice-to-haves (years thresholds, specific company experience, open source contributions)

Company name (context): {company_name}

Job description:
{jd_text}"""


def _strip_json_fences(text: str) -> str:
    """Remove markdown code fences if the model wraps the JSON anyway."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


class LLMResult:
    def __init__(self, raw: dict):
        self.category_scores: dict[str, dict] = raw["category_scores"]
        self.you_actually_qualify: str = raw["you_actually_qualify"]
        self.most_egregious_signal: str = raw["most_egregious_signal"]
        self.confidence: float = float(raw.get("confidence", 0.8))


async def run_gemini_pipeline(jd_text: str, company_name: str) -> LLMResult:
    model = _get_model()

    prompt = USER_PROMPT_TEMPLATE.format(
        jd_text=jd_text,
        company_name=company_name or "Not specified",
    )

    # Gemini's generate_content is synchronous; wrap in asyncio via caller's
    # run_in_executor so we don't block the event loop (see routers/analyze.py).
    response = model.generate_content(prompt)
    raw_text = response.text
    cleaned = _strip_json_fences(raw_text)
    parsed = json.loads(cleaned)
    return LLMResult(parsed)
