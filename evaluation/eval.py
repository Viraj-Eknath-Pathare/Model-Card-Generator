"""
Run: python -m evaluation.eval
Produces a results table printed to stdout + saved to evaluation/results.json
"""
import json
import time
from huggingface_hub import hf_hub_download
from core.llm import generate_json
from core.rag import build_retriever, retrieve_context
from core.prompts import structured_card_prompt
from core.guardrails import (numeric_grounding_check, claim_level_verification,
                             groundedness_score)
from schemas.model_card import ModelCard

REQUIRED = ["model_details", "intended_use", "limitations", "ethical_considerations"]


def _fetch(model_id):
    try:
        p = hf_hub_download(repo_id=model_id, filename="README.md")
        return open(p).read()
    except Exception:
        return None


def run_one(model_id):
    readme = _fetch(model_id)
    if not readme:
        return {"model": model_id, "error": "no_readme"}
    t0 = time.time()
    retriever = build_retriever(readme)
    ctx = retrieve_context(retriever, "model details intended use limitations ethics", k=4)
    card: ModelCard = generate_json(structured_card_prompt(ctx, "MIT"), ModelCard)
    latency = round(time.time() - t0, 2)

    filled = sum(1 for k in REQUIRED if getattr(card, k))
    completeness = round(filled / len(REQUIRED), 2)
    flagged = numeric_grounding_check(card.model_dump_json(), ctx)
    verifs = claim_level_verification(card.model_dump_json(), ctx)
    return {
        "model": model_id,
        "latency_s": latency,
        "section_completeness": completeness,
        "numeric_flags": len(flagged),
        "groundedness": groundedness_score(verifs),
    }


if __name__ == "__main__":
    models = json.load(open("evaluation/test_models.json"))
    results = [run_one(m) for m in models]
    json.dump(results, open("evaluation/results.json", "w"), indent=2)
    for r in results:
        print(r)