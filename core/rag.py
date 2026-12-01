from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
import streamlit as st


@st.cache_resource
def get_embeddings():
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


def build_retriever(readme_text: str):
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_text(readme_text)
    if not chunks:
        chunks = [readme_text[:500]]
    return Chroma.from_texts(chunks, get_embeddings())


def retrieve_context(retriever, query: str, k: int = 3) -> str:
    docs = retriever.similarity_search(query, k=k)
    return "\n\n".join(d.page_content for d in docs)