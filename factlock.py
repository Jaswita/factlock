"""FactLock: generate fundraising ad copy from a fact sheet, then verify it.

The verifier is deterministic (no AI, no API key) so it can catch what the
generator gets wrong. The generator is optional: it uses the Anthropic API if
ANTHROPIC_API_KEY is set, otherwise it falls back to fixed templates.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass

# Words/phrases that are risky in fundraising ads unless the fact sheet says so.
RISKY_TERMS = {
    "orphan": "Label not in the facts; harms dignity",
    "starving": "Shock claim; can fail ad review",
    "poor": "Label not in the facts; prefer the fact sheet's wording",
    "80g": "Unverified tax claim",
    "tax-deductible": "Unverified tax claim",
    "tax deductible": "Unverified tax claim",
    "thousands": "Fabricated social proof unless the facts say so",
    "forever": "Overpromise",
    "don't be left behind": "Pressure language",
    "last chance": "Pressure language unless a real deadline exists",
    "hurry": "Pressure language",
    "guarantee": "Overpromise",
    "100%": "Absolute claim",
    "village": "Location not in the facts",
    "years of": "Duration not in the facts",
}

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
MAX_ONIMAGE_WORDS = 25  # about 20 words of copy plus a short call to action


@dataclass
class Finding:
    level: str  # "FAIL" or "WARN"
    rule: str
    detail: str


def _norm(text: str) -> str:
    return text.translate(DEVANAGARI_DIGITS)


_UNITS = {"lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "lacs": 100_000,
          "crore": 10_000_000, "crores": 10_000_000}


def numbers_in(text: str) -> set[str]:
    """Numbers as canonical strings. '1,839'=='1839'; '30 lakh'=='30,00,000'."""
    found = set()
    for num, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(lakhs?|lacs?|crores?))?",
                                _norm(text).lower()):
        value = float(num.replace(",", "").rstrip("."))
        if unit:
            value *= _UNITS[unit]
        found.add(str(int(value)) if value == int(value) else str(value))
    return found


def verify(copy: str, facts: str) -> list[Finding]:
    """Return findings for `copy` checked against `facts`. Empty list = clean."""
    out: list[Finding] = []
    facts_l = _norm(facts).lower()
    copy_l = _norm(copy).lower()

    # 1. Every number in the copy must appear in the fact sheet.
    for n in sorted(numbers_in(copy) - numbers_in(facts)):
        out.append(Finding("FAIL", "unsupported-number",
                           f"'{n}' is not in the fact sheet"))

    # 2. Risky terms, unless the fact sheet itself uses them.
    for term, why in RISKY_TERMS.items():
        pat = r"(?<![\w])" + re.escape(term) + r"(?:s|es)?(?![\w])"
        if re.search(pat, copy_l) and not re.search(pat, facts_l):
            out.append(Finding("FAIL", "risky-term", f"'{term}': {why}"))

    # 3. Capitalised words that are not in the facts (invented names/places).
    fact_words = set(re.findall(r"[a-z']+", facts_l))
    for sentence in re.split(r"(?<=[.!?])\s+|\n", copy):
        words = re.findall(r"[A-Za-z']+", sentence)
        for w in words[1:]:  # skip sentence-initial capital
            if w[0].isupper() and not w.isupper() and w.lower() not in fact_words:
                out.append(Finding("WARN", "unknown-name",
                                   f"'{w}' is not in the fact sheet; invented name or place?"))

    # 4. Length of on-image text.
    wc = len(copy.split())
    if wc > MAX_ONIMAGE_WORDS:
        out.append(Finding("WARN", "too-long",
                           f"{wc} words; on-image text works best under {MAX_ONIMAGE_WORDS}"))

    return out


def passed(findings: list[Finding]) -> bool:
    return not any(f.level == "FAIL" for f in findings)


# ---------------------------------------------------------------- generation
PROMPT = """You write on-image ad copy for a fundraising campaign in India.
Use ONLY the facts below. Never invent numbers, years, names, places, quotes,
tax claims or social proof. Do not use labels like orphan, poor or starving.
No pressure language. At most 20 words plus a short call to action.
Tone: {tone}. Language: {lang}.

FACTS:
{facts}

Return only the ad copy."""


def generate(facts: str, tone: str = "emotion-led", lang: str = "English") -> tuple[str, str]:
    """Return (copy, source) where source is 'claude' or 'template'."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        body = json.dumps({
            "model": "claude-sonnet-5-5",
            "max_tokens": 300,
            "messages": [{"role": "user",
                          "content": PROMPT.format(tone=tone, lang=lang, facts=facts)}],
        }).encode()
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages", data=body,
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
        return data["content"][0]["text"].strip(), "claude"
    return _template(tone, lang), "template"


def _template(tone: str, lang: str) -> str:
    hindi = lang.lower().startswith("hi")
    if tone.startswith("emotion"):
        return ("80 साल की उम्र में, अपनी जमा-पूँजी लगाकर वो 72 बच्चों को पढ़ा रहे हैं। स्कूल को सहारा दें →"
                if hindi else
                "At 80, he is using his own savings to teach, feed and shelter 72 children. Help keep the school going →")
    return ("72 बच्चे। मुफ़्त शिक्षा, खाना, सुरक्षित ठिकाना। स्कूल को सहारा दें →"
            if hindi else
            "72 children. Free education, food and a safe place to stay. Help keep it going →")


def report(copy: str, facts: str) -> str:
    fs = verify(copy, facts)
    lines = [f"RESULT: {'PASS' if passed(fs) else 'FAIL'}"]
    lines += [f"  [{f.level}] {f.rule}: {f.detail}" for f in fs]
    return "\n".join(lines)
