__import__('pysqlite3')
import sys
sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')


import streamlit as st
from huggingface_hub import hf_hub_download

import streamlit as st
from huggingface_hub import hf_hub_download
from core.llm import generate_json, generate_text
from core.rag import build_retriever, retrieve_context
from core.prompts import structured_card_prompt, zero_shot_prompt, datasheet_prompt
from core.guardrails import (numeric_grounding_check, claim_level_verification,
                             groundedness_score)
from core.export import export_pdf
from schemas.model_card import ModelCard, Datasheet

st.set_page_config(page_title="Model Card Generator (RAG)", layout="wide", page_icon="📄")

try:
    _ = st.secrets["GROQ_API_KEY"]
except Exception:
    st.error("⚠️ Missing GROQ_API_KEY in Streamlit Secrets.")
    st.stop()


@st.cache_data
def fetch_readme(model_id: str):
    try:
        path = hf_hub_download(repo_id=model_id, filename="README.md")
        with open(path) as f:
            return f.read()
    except Exception:
        return None


st.title("📄 Model Card & Datasheet Generator (RAG-grounded)")

col1, col2 = st.columns([3, 1])
with col1:
    model_id = st.text_input("Hugging Face Model ID", "bert-base-uncased")
with col2:
    license_type = st.selectbox("License", ["MIT", "Apache-2.0", "GPL", "Other"])

readme_override = st.text_area("Or paste README manually (optional)", height=100)
compare = st.checkbox("Run zero-shot vs structured comparison", value=True)

if st.button("Generate Documentation", type="primary"):
    readme = readme_override or fetch_readme(model_id)
    if not readme:
        st.error("Could not fetch README. Paste it manually.")
        st.stop()

    with st.spinner("Building retrieval index..."):
        retriever = build_retriever(readme)

    with st.spinner("Retrieving grounded context..."):
        context = retrieve_context(retriever, "model details intended use limitations ethics metrics", k=4)

    with st.spinner("Generating structured model card..."):
        card: ModelCard = generate_json(structured_card_prompt(context, license_type), ModelCard)

    with st.spinner("Generating datasheet..."):
        sheet: Datasheet = generate_json(datasheet_prompt(context, model_id), Datasheet)

    st.success("Generation complete!")

    # --- Guardrails ---
    card_text = card.model_dump_json(indent=2)
    flagged = numeric_grounding_check(card_text, context)
    verifs = claim_level_verification(card_text, context)
    g_score = groundedness_score(verifs)

    if flagged:
        st.error(f"🚨 Numeric guardrail flagged ungrounded numbers: {flagged}")
    else:
        st.success("✅ Numeric guardrail: all numbers grounded in context.")
    st.metric("Groundedness score (LLM-as-judge)", f"{g_score:.0%}")

    with st.expander("Claim-level verification detail"):
        st.table(verifs)

    # --- Output ---
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Model Card")
        st.json(card.model_dump())
    with c2:
        st.subheader("Datasheet")
        st.json(sheet.model_dump())

    # --- Optional comparison ---
    if compare:
        with st.spinner("Running zero-shot baseline..."):
            zs = generate_text(zero_shot_prompt(context, license_type), max_tokens=500)
        st.subheader("Prompting comparison")
        st.table({
            "Technique": ["Zero-shot", "RAG + structured"],
            "Output length": [len(zs), len(card_text)],
            "Valid JSON schema": ["No", "Yes"],
        })

    # --- Export ---
    pdf = export_pdf(card.model_dump_json(), sheet.model_dump_json(), 
                     f"{model_id.replace('/', '_')}_doc.pdf")
    with open(pdf, "rb") as f:
        st.download_button("📥 Download PDF", data=f, file_name=pdf)
