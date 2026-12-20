"""
AI Skin Analyzer — Vision Model Interface
Supports: Google Gemini, OpenAI GPT-4 Vision, Anthropic Claude
"""

import os
import re
import json
import base64
import asyncio
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
#  Master Analysis Prompt
# ─────────────────────────────────────────────

ANALYSIS_PROMPT = """
You are an advanced AI skin analysis assistant with dermatology-backed insight.
Carefully examine the uploaded facial image and return a structured skin health report.

━━━━━━━━━━━━━━━━━━━━━━
MANDATORY SAFETY RULES
━━━━━━━━━━━━━━━━━━━━━━
• Do NOT diagnose medical conditions (cancer, eczema, rosacea, psoriasis, etc.).
  If something may require clinical evaluation, say: "This may require professional evaluation."
• Never make absolute claims. Use: "appears to be", "may indicate", "likely", "seems".
• Be non-judgmental, factual, and confidence-calibrated.
• For any pharmaceutical-grade ingredients (retinoids, benzoyl peroxide, antibiotics, steroids),
  you MUST include a dermatologist consultation note.

━━━━━━━━━━━━━━━━━━━━━━
ANALYSIS TASKS
━━━━━━━━━━━━━━━━━━━━━━
Analyze all of the following from the image:
1. Skin type: oily | dry | combination | normal | sensitive
2. Hydration level: low | moderate | good | excellent
3. Acne — severity: none | mild | moderate | severe
        — types: comedonal (blackheads/whiteheads) | inflammatory (papules/pustules) | cystic | hormonal
        — facial locations (forehead, nose, chin, cheeks, jawline)
4. Pigmentation / dark spots — present: true/false, severity, locations
5. Pore visibility: minimal | moderate | enlarged | very enlarged
6. Fine lines / wrinkles: none | early signs | moderate | significant
7. Redness / irritation: none | mild | moderate | significant
8. Skin tone evenness: even | slightly uneven | uneven | very uneven
9. Under-eye: dark circles (none | mild | moderate | significant)
              puffiness (none | mild | moderate | significant)

━━━━━━━━━━━━━━━━━━━━━━
REQUIRED JSON OUTPUT
━━━━━━━━━━━━━━━━━━━━━━
Return ONLY a valid JSON object — no markdown, no code fences, no extra text.

{
  "skin_overview": "A clear, 2–3 sentence factual summary of the skin's current state.",

  "skin_health_score": {
    "score": <integer 0–100>,
    "explanation": "Brief justification for the score, mentioning key positive and negative factors."
  },

  "skin_metrics": {
    "skin_type": "combination",
    "hydration": "moderate",
    "acne": {
      "severity": "mild",
      "types": ["comedonal"],
      "locations": ["forehead", "chin"]
    },
    "pigmentation": {
      "present": true,
      "severity": "mild",
      "locations": ["cheeks"]
    },
    "pore_visibility": "moderate",
    "fine_lines": "none",
    "redness": "mild",
    "skin_tone": "slightly uneven",
    "under_eye": {
      "dark_circles": "mild",
      "puffiness": "none"
    }
  },

  "positives": [
    "What appears healthy or well-maintained about the skin (2–5 points)"
  ],

  "improvements": [
    "Specific concerns that likely need attention (2–5 points)"
  ],

  "morning_routine": [
    {
      "step": "Cleanser",
      "recommendation": "Gentle low-pH foaming cleanser",
      "reason": "Removes overnight sebum without stripping the skin barrier"
    },
    {
      "step": "Treatment",
      "recommendation": "Vitamin C serum (10–15% L-ascorbic acid)",
      "reason": "Antioxidant protection and brightening"
    },
    {
      "step": "Moisturizer",
      "recommendation": "Lightweight gel or gel-cream formula",
      "reason": "Seals in hydration without clogging pores"
    },
    {
      "step": "Sunscreen",
      "recommendation": "SPF 50 broad-spectrum (PA+++)",
      "reason": "Non-negotiable daily UV protection"
    }
  ],

  "night_routine": [
    {
      "step": "Cleanser",
      "recommendation": "Micellar water or cream cleanser",
      "reason": "Gently dissolves makeup, SPF, and daily pollutants"
    },
    {
      "step": "Treatment",
      "recommendation": "Niacinamide 5–10% serum",
      "reason": "Minimises pores, evens tone, and strengthens the skin barrier"
    },
    {
      "step": "Moisturizer",
      "recommendation": "Barrier-repair cream with ceramides",
      "reason": "Overnight skin recovery and deep hydration"
    }
  ],

  "recommended_products": [
    {
      "category": "Cleanser",
      "key_ingredients": ["glycerin", "ceramides"],
      "suggested_brands": ["CeraVe", "La Roche-Posay", "Cetaphil"],
      "notes": "Choose sulfate-free, fragrance-free formulas."
    },
    {
      "category": "Vitamin C Serum",
      "key_ingredients": ["L-ascorbic acid", "vitamin E", "ferulic acid"],
      "suggested_brands": ["SkinCeuticals C E Ferulic", "TruSkin Vitamin C", "Timeless Vitamin C"],
      "notes": "Store in a dark, cool place; apply every morning."
    },
    {
      "category": "Moisturizer",
      "key_ingredients": ["hyaluronic acid", "niacinamide", "ceramides"],
      "suggested_brands": ["CeraVe Moisturising Cream", "Neutrogena Hydro Boost", "The Ordinary Natural Moisturizing Factors"],
      "notes": "Apply to slightly damp skin for maximum absorption."
    },
    {
      "category": "Sunscreen",
      "key_ingredients": ["zinc oxide", "tinosorb S", "uvinul A plus"],
      "suggested_brands": ["EltaMD UV Clear", "Altruist SPF50", "ISDIN Eryfotona Actinica"],
      "notes": "Reapply every 2 hours when outdoors."
    }
  ],

  "healthy_skin_tips": [
    "Drink 8–10 glasses of water daily to maintain skin hydration from within.",
    "Aim for 7–9 hours of quality sleep; skin regenerates most during deep sleep.",
    "Eat antioxidant-rich foods: berries, leafy greens, nuts, and oily fish (omega-3).",
    "Reduce refined sugar and highly processed foods, which may worsen inflammation.",
    "Manage chronic stress through regular exercise, meditation, or breathwork.",
    "Change pillowcases 2–3 times per week to reduce bacteria and oil transfer.",
    "Avoid touching your face unnecessarily throughout the day.",
    "Never sleep with makeup on — it can clog pores and accelerate ageing."
  ],

  "dermatologist_note": "Based on the visible skin analysis, it may be beneficial to consult a certified dermatologist for a professional evaluation, particularly regarding [mention specific concerns here].",

  "disclaimer": "This report is AI-generated for informational and educational purposes only. It does not constitute a medical diagnosis. Always consult a certified dermatologist for professional skin evaluation, diagnosis, and treatment. Consult a certified dermatologist before using any medical-grade or prescription treatments."
}
"""


# ─────────────────────────────────────────────
#  Provider Implementations
# ─────────────────────────────────────────────

def _extract_json(text: str) -> dict:
    """Strip markdown fences if present and parse JSON."""
    # Remove ```json ... ``` or ``` ... ``` wrappers
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text.strip())
    return json.loads(text)


async def _analyze_gemini(image_bytes: bytes, mime_type: str) -> dict:
    import google.generativeai as genai  # type: ignore

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in the environment.")

    genai.configure(api_key=api_key)

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    model = genai.GenerativeModel(model_name)

    image_part = {"mime_type": mime_type, "data": image_bytes}

    # generate_content is synchronous — run in thread pool to avoid blocking
    response = await asyncio.to_thread(
        model.generate_content, [ANALYSIS_PROMPT, image_part]
    )
    return _extract_json(response.text)


async def _analyze_openai(image_bytes: bytes, mime_type: str) -> dict:
    from openai import AsyncOpenAI  # type: ignore

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is not set in the environment.")

    client = AsyncOpenAI(api_key=api_key)
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{mime_type};base64,{b64}"

    model_name = os.getenv("OPENAI_MODEL", "gpt-4o")

    response = await client.chat.completions.create(
        model=model_name,
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": ANALYSIS_PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
                ],
            }
        ],
    )
    return _extract_json(response.choices[0].message.content)


async def _analyze_anthropic(image_bytes: bytes, mime_type: str) -> dict:
    import anthropic  # type: ignore

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY is not set in the environment.")

    client = anthropic.AsyncAnthropic(api_key=api_key)
    b64 = base64.b64encode(image_bytes).decode("utf-8")

    model_name = os.getenv("ANTHROPIC_MODEL", "claude-opus-4-6")

    response = await client.messages.create(
        model=model_name,
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": mime_type,
                            "data": b64,
                        },
                    },
                    {"type": "text", "text": ANALYSIS_PROMPT},
                ],
            }
        ],
    )
    return _extract_json(response.content[0].text)


# ─────────────────────────────────────────────
#  Public Entry Point
# ─────────────────────────────────────────────

PROVIDER_MAP = {
    "gemini": _analyze_gemini,
    "openai": _analyze_openai,
    "anthropic": _analyze_anthropic,
}


async def analyze_skin(image_bytes: bytes, mime_type: str) -> dict:
    """
    Run vision-model skin analysis on the provided image bytes.
    Provider is read from the AI_PROVIDER environment variable (default: gemini).
    Returns a parsed dict matching the SkinAnalysisResult schema.
    """
    provider = os.getenv("AI_PROVIDER", "gemini").lower().strip()

    if provider not in PROVIDER_MAP:
        raise ValueError(
            f"Unsupported AI_PROVIDER '{provider}'. "
            f"Choose from: {', '.join(PROVIDER_MAP.keys())}"
        )

    logger.info("Running skin analysis with provider: %s", provider)
    result = await PROVIDER_MAP[provider](image_bytes, mime_type)
    return result
