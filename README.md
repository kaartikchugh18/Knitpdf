# Knit❤️PDF — AI-Powered PDF Toolkit & RAG Assistant

**Knit❤️PDF** is a fast, full-stack web application that combines classic iLovePDF-style document utilities with a Retrieval-Augmented Generation (RAG) engine, automatic **Gemini Vision OCR** for scanned PDFs, and interactive cited Q&A.

🔗 **Live Demo:** [![Launch KnitPDF](https://shields.io❤️PDF-Live_App-e5322d?style=for-the-badge&logo=streamlit&logoColor=white)](https://knitpdf.streamlit.app/)



---

## ✨ Key Features

### 🧠 AI, Vision OCR & RAG Tools
* **Interactive Ask PDF with Citations:** Automatically indexes uploaded PDFs on upload and lets users chat with documents in real time, retrieving top matching chunks via cosine similarity (`gemini-embedding-001`) and generating grounded answers with `[Page X]` citations (`gemini-3.5-flash-lite`).
* **Smart Topic Extract:** Enter any concept or keyword—**Knit❤️PDF** embeds each page, ranks semantic relevance, and builds a brand-new downloadable PDF containing only the matching pages.
* **Automatic Scanned PDF OCR:** Detects image-only or scanned pages with no selectable text and automatically extracts readable text using **Gemini Vision OCR** (`gemini-3.5-flash-lite`) with `@st.cache_data` caching—requiring zero extra system OCR installs.
* **Session Embedding Caching:** Caches vector embeddings per document so follow-up questions are instantaneous while minimizing API usage.

### ⚡ Instant PDF & File Utilities (Zero LLM Overhead)
* **Merge & Split PDF:** Combine multiple PDFs or slice custom page ranges (e.g., `1-3, 5, 8-10`) in milliseconds using `PyMuPDF`.
* **Compress & Rotate:** Downsample embedded images with `Pillow` to shrink file sizes and rotate pages (90°, 180°, 270°).
* **Office & Image Converters:** Convert **Word** (`.doc/.docx`), **PowerPoint** (`.ppt/.pptx`), **Excel** (`.xls/.xlsx`), and **Images** (`.jpg/.png/.webp`) into clean PDFs via headless LibreOffice and PyMuPDF.

---

## 🏗️ Project Architecture

    knitpdf/
    ├── app.py              # iLovePDF-inspired card UI, category filters, chat Q&A & routing
    ├── pdf_ops.py          # Deterministic PDF ops, Gemini Vision OCR fallback, compression & Office conversion
    ├── rag_engine.py       # Overlapping chunking, cached embeddings & grounded Gemini Q&A
    ├── requirements.txt    # Python dependencies (streamlit, pymupdf, numpy, google-genai, Pillow)
    └── packages.txt        # System dependency (libreoffice) for cloud Office-to-PDF conversion

---

## 🚀 Run Locally

1. **Clone the repository:**

       git clone https://github.com
       cd ai-pdf-toolkit

2. **Create a virtual environment & install dependencies:**

       python -m venv venv
       source venv/bin/activate   # On Windows use: venv\Scripts\activate
       pip install -r requirements.txt

3. **Configure your Gemini API key:**
   Create a `.streamlit/secrets.toml` file inside the project folder and add:

       GEMINI_API_KEY = "your_gemini_api_key"

4. **Launch the application:**

       streamlit run app.py
