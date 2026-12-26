import numpy as np
import streamlit as st
from google import genai

@st.cache_data(show_spinner=False)
def embed_texts_cached(texts: tuple[str, ...], api_key: str) -> np.ndarray:
    """Computes and caches normalized embeddings so repeated queries on the same PDF are instant."""
    client = genai.Client(api_key=api_key)
    res = client.models.embed_content(
        model="gemini-embedding-001",
        contents=list(texts),
    )
    vecs = np.array([e.values for e in res.embeddings], dtype=np.float32)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    return vecs / np.maximum(norms, 1e-10)

def chunk_pages(pages: list[dict], chunk_size: int = 800, overlap: int = 120) -> list[dict]:
    """Splits page text into overlapping chunks while keeping page metadata."""
    chunks = []
    for p in pages:
        text = p["text"]
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append({"page": p["page"], "text": text[start:end]})
            start += chunk_size - overlap
    return chunks

def find_relevant_pages(pages: list[dict], topic: str, api_key: str, top_k: int = 3) -> list[int]:
    """Finds the top matching page numbers for Smart Topic Extract."""
    page_texts = tuple(p["text"] for p in pages)
    page_vecs = embed_texts_cached(page_texts, api_key)
    query_vec = embed_texts_cached((topic,), api_key)[0]

    scores = page_vecs @ query_vec
    top_indices = np.argsort(scores)[::-1][:top_k]
    return [pages[i]["page"] for i in top_indices]

def ask_pdf_with_citations(chunks: list[dict], question: str, api_key: str, top_k: int = 4) -> tuple[str, list[dict]]:
    """Retrieves top chunks (using cached embeddings) and generates a cited answer."""
    chunk_texts = tuple(c["text"] for c in chunks)
    chunk_vecs = embed_texts_cached(chunk_texts, api_key)
    query_vec = embed_texts_cached((question,), api_key)[0]

    scores = chunk_vecs @ query_vec
    top_indices = np.argsort(scores)[::-1][:top_k]
    retrieved = [chunks[i] for i in top_indices]

    context = "\n\n".join([f"[Page {c['page']}]: {c['text']}" for c in retrieved])
    prompt = f"""You are a helpful PDF assistant. Answer the user's question using ONLY the context below.
Cite the page number like [Page X] after every fact. If the answer is not in the context, say "I couldn't find that in the uploaded PDF."

Context:
{context}

Question: {question}
Answer:"""

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text, retrieved
