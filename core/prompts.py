import json
from schemas.model_card import ModelCard

CARD_SCHEMA_HINT = """
Return ONLY a JSON object with these keys:
- model_details (string)
- intended_use (string)
- limitations (array of strings)
- ethical_considerations (array of strings)
- metrics (array of {name, value, source})
- unsupported_claims (array of strings, empty if none)
"""

def structured_card_prompt(context: str, license_type: str) -> str:
    # Get the exact schema from Pydantic
    schema_json = json.dumps(ModelCard.model_json_schema(), indent=2)
    
    return f"""You are a Responsible AI documentation assistant.
Draft a model card using ONLY the context below. If information is missing,
write "Not specified" — do NOT invent facts or numbers.

You MUST return a JSON object that strictly follows this JSON schema:
{schema_json}

License: {license_type}

CONTEXT:
{context}

Model card JSON:"""

def zero_shot_prompt(context: str, license_type: str) -> str:
    return f"Write a model card for this README. License: {license_type}. README: {context}"

def datasheet_prompt(context: str, model_id: str) -> str:
    return f"""Create a Dataset Datasheet for the dataset used by {model_id}.
Use ONLY the context. If missing, write "Not specified".
Return JSON with keys: motivation, composition, collection_process, uses, limitations.

CONTEXT:
{context}
Datasheet JSON:"""

def verify_claim_prompt(claim: str, context: str) -> str:
    return f"""CONTEXT:
{context}

CLAIM:
{claim}

Is the CLAIM fully supported by the CONTEXT? Reply with ONLY JSON:
{{"verdict": "SUPPORTED" | "UNSUPPORTED" | "PARTIAL", "evidence": "short quote or 'none'"}}"""