# 📄 KnitPDF — AI-Powered PDF Toolkit & RAG Assistant

**KnitPDF** is a fast, full-stack web application that combines classic iLovePDF-style document utilities with a Retrieval-Augmented Generation (RAG) engine, automatic OCR for scanned PDFs, and cited Q&A.

🔗 **Live Demo:** (https://knitpdf.streamlit.app/)

---

## ✨ Key Features

### 🧠 AI, OCR & RAG Tools
* **Ask PDF with Citations:** Chunks uploaded documents with page-level metadata, retrieves the top matching passages via cosine similarity (`gemini-embedding-001`), and generates grounded answers with `[Page X]` references (`gemini-2.5-flash`).
* **Smart Topic Extract:** Enter any concept or keyword—KnitPDF embeds each page, ranks semantic relevance, and builds a brand-new downloadable PDF containing only the matching pages.
* **Automatic Scanned PDF OCR:** Detects image-only or scanned pages with no selectable text and automatically extracts readable text using **Tesseract OCR** (`pytesseract`) so both AI tools and search work on scanned documents.
* **Session Embedding Caching:** Uses `@st.cache_data` to cache vector embeddings per document, making follow-up queries near-instant while minimizing API usage.

### ⚡ Instant PDF & File Utilities (Zero LLM Overhead)
* **Merge & Split PDF:** Combine multiple PDFs or slice custom page ranges (e.g., `1-3, 5, 8-10`) in milliseconds using `PyMuPDF`.
* **Compress & Rotate:** Downsample embedded images with `Pillow` to shrink file sizes and rotate pages (90°, 180°, 270°).
* **Office & Image Converters:** Convert **Word** (`.doc/.docx`), **PowerPoint** (`.ppt/.pptx`), **Excel** (`.xls/.xlsx`), and **Images** (`.jpg/.png/.webp`) into clean PDFs via headless LibreOffice and PyMuPDF.

---

## 🏗️ Project Architecture

    knitpdf/
    ├── app.py              # Custom card-grid UI, session state & tool routing (Streamlit)
    ├── pdf_ops.py          # Deterministic PDF ops, Tesseract OCR fallback, compression & Office conversion
    ├── rag_engine.py       # Overlapping chunking, cached embeddings & grounded Gemini Q&A
    ├── requirements.txt    # Python dependencies (streamlit, pymupdf, numpy, google-genai, Pillow, pytesseract)
    └── packages.txt        # System dependencies (libreoffice, tesseract-ocr) for Streamlit Cloud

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
