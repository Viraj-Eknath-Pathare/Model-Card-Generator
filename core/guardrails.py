import re
import json
from core.llm import generate_text
from core.prompts import verify_claim_prompt

_NUM_RE = re.compile(r"\b\d+(?:[\.,]\d+)?\s?(?:%|B|M|K|billion|million|thousand)?\b", re.I)


def _normalize_number(n: str) -> str:
    n = n.strip().lower().replace(",", "")
    mult = 1
    if n.endswith("b") or "billion" in n:
        mult = 1_000_000_000
    elif n.endswith("m") or "million" in n:
        mult = 1_000_000
    elif n.endswith("k") or "thousand" in n:
        mult = 1_000
    num = re.sub(r"[^0-9\.]", "", n)
    try:
        return str(int(float(num) * mult))
    except ValueError:
        return n


def numeric_grounding_check(generated_text: str, context: str) -> list[str]:
    """Layer 1: flag numbers in the card that don't appear (normalized) in context."""
    ctx_nums = {_normalize_number(m) for m in _NUM_RE.findall(context)}
    flagged = []
    for m in _NUM_RE.findall(generated_text):
        if len(m) <= 1:
            continue
        if _normalize_number(m) not in ctx_nums:
            flagged.append(m)
    return sorted(set(flagged))


def claim_level_verification(card_text: str, context: str, max_claims: int = 6) -> list[dict]:
    """Layer 2: LLM-as-judge per sentence."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", card_text) if len(s.strip()) > 30]
    results = []
    for claim in sentences[:max_claims]:
        raw = generate_text(verify_claim_prompt(claim, context), max_tokens=150)
        try:
            verdict = json.loads(raw)
        except json.JSONDecodeError:
            verdict = {"verdict": "UNKNOWN", "evidence": "parse error"}
        results.append({"claim": claim, "verdict": verdict.get("verdict"),
                        "evidence": verdict.get("evidence")})
    return results


def groundedness_score(verifications: list[dict]) -> float:
    if not verifications:
        return 0.0
    supported = sum(1 for v in verifications if v["verdict"] == "SUPPORTED")
    return round(supported / len(verifications), 3)