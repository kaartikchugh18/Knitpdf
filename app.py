import fitz
import streamlit as st
from pdf_ops import (
    compress_pdf,
    extract_pages_text,
    images_to_pdf,
    merge_pdfs,
    office_to_pdf,
    parse_page_ranges,
    rotate_pdf,
    slice_pdf_by_pages,
)
from rag_engine import ask_pdf_with_citations, chunk_pages, find_relevant_pages

st.set_page_config(
    page_title="PDFCraft AI — Free Online PDF & RAG Tools",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- CUSTOM ILOVEPDF-INSPIRED CSS ---
st.markdown("""
<style>
    /* Hide sidebar and Streamlit chrome */
    [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
    #MainMenu, footer { visibility: hidden; }
    .block-container { max-width: 1120px; padding-top: 2rem; padding-bottom: 3rem; }

    /* Hero banner */
    .hero-box { text-align: center; padding: 1.2rem 1rem 2rem 1rem; }
    .hero-title { font-size: 2.5rem; font-weight: 800; color: #1f2937; margin-bottom: 0.4rem; }
    .hero-title span { color: #e5322d; }
    .hero-sub { font-size: 1.1rem; color: #6b7280; max-width: 680px; margin: 0 auto; }

    /* Tool Cards */
    .tool-card {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 14px;
        padding: 1.25rem 1.1rem 0.6rem 1.1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        min-height: 155px;
    }
    .tool-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 20px rgba(229, 50, 45, 0.12);
        border-color: #fca5a5;
    }
    .tool-icon { font-size: 2rem; margin-bottom: 0.35rem; }
    .tool-title { font-size: 1.08rem; font-weight: 700; color: #111827; margin-bottom: 0.25rem; }
    .tool-desc { font-size: 0.86rem; color: #6b7280; line-height: 1.35; }
    .ai-badge {
        display: inline-block; background: #fee2e2; color: #dc2626;
        font-size: 0.7rem; font-weight: 700; padding: 2px 7px;
        border-radius: 999px; margin-left: 6px; vertical-align: middle;
    }

    /* Primary red buttons like iLovePDF */
    div.stButton > button {
        background-color: #e5322d; color: white; border: none;
        border-radius: 8px; font-weight: 600; padding: 0.5rem 1.2rem; width: 100%;
    }
    div.stButton > button:hover { background-color: #c8231e; color: white; }
</style>
""", unsafe_allow_html=True)

# Load API key silently from server secrets (never shown to end users)
api_key = ""
try:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    api_key = ""

TOOLS = [
    {"id": "ask", "icon": "💬", "title": "Ask PDF", "ai": True, "desc": "Chat with any PDF and get grounded answers with exact page citations."},
    {"id": "smart_extract", "icon": "🧠", "title": "Smart Topic Extract", "ai": True, "desc": "Describe a topic—AI finds the matching pages and builds a new PDF."},
    {"id": "merge", "icon": "🔗", "title": "Merge PDF", "ai": False, "desc": "Combine multiple PDFs in the exact order you want in seconds."},
    {"id": "split", "icon": "✂️", "title": "Split PDF", "ai": False, "desc": "Extract specific page ranges (e.g., 1-3, 5) into a clean new PDF."},
    {"id": "compress", "icon": "🗜️", "title": "Compress PDF", "ai": False, "desc": "Reduce PDF file size while keeping your pages sharp and readable."},
    {"id": "rotate", "icon": "🔄", "title": "Rotate PDF", "ai": False, "desc": "Rotate all pages of your PDF 90°, 180°, or 270° clockwise."},
    {"id": "img2pdf", "icon": "🖼️", "title": "Image to PDF", "ai": False, "desc": "Convert JPG, PNG, or WebP images into a single combined PDF."},
    {"id": "word2pdf", "icon": "📝", "title": "Word to PDF", "ai": False, "desc": "Turn DOC and DOCX documents into clean, shareable PDFs."},
    {"id": "ppt2pdf", "icon": "📊", "title": "PowerPoint to PDF", "ai": False, "desc": "Convert PPT and PPTX slide decks into crisp PDF handouts."},
    {"id": "excel2pdf", "icon": "📈", "title": "Excel to PDF", "ai": False, "desc": "Convert XLS and XLSX spreadsheets into formatted PDF pages."},
]

if "active_tool" not in st.session_state:
    st.session_state.active_tool = None

# --- HOME VIEW: ILOVEPDF TOOL GRID ---
if st.session_state.active_tool is None:
    st.markdown("""
    <div class="hero-box">
        <div class="hero-title">Every tool you need to work with <span>PDFs</span></div>
        <div class="hero-sub">Merge, split, compress, convert Office files & images, or use AI RAG search with page citations—100% free.</div>
    </div>
    """, unsafe_allow_html=True)

    cols_per_row = 4
    for row_start in range(0, len(TOOLS), cols_per_row):
        cols = st.columns(cols_per_row, gap="medium")
        for idx, tool in enumerate(TOOLS[row_start : row_start + cols_per_row]):
            with cols[idx]:
                badge = '<span class="ai-badge">AI RAG</span>' if tool["ai"] else ""
                st.markdown(f"""
                <div class="tool-card">
                    <div class="tool-icon">{tool['icon']}</div>
                    <div class="tool-title">{tool['title']}{badge}</div>
                    <div class="tool-desc">{tool['desc']}</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Open {tool['title']}", key=f"btn_{tool['id']}"):
                    st.session_state.active_tool = tool["id"]
                    st.rerun()
        st.write("")

# --- ACTIVE TOOL WORKSPACE ---
else:
    tool_info = next(t for t in TOOLS if t["id"] == st.session_state.active_tool)
    top_col1, top_col2 = st.columns([1, 5])
    with top_col1:
        if st.button("← All Tools"):
            st.session_state.active_tool = None
            st.rerun()

    st.markdown(f"## {tool_info['icon']} {tool_info['title']}")
    st.caption(tool_info["desc"])
    st.divider()

    tid = tool_info["id"]

    if tid == "merge":
        files = st.file_uploader("Select 2 or more PDF files", type="pdf", accept_multiple_files=True)
        if files and len(files) >= 2 and st.button("Merge PDFs"):
            out = merge_pdfs([f.read() for f in files])
            st.success(f"Combined {len(files)} PDFs!")
            st.download_button("⬇️ Download Merged PDF", out, "merged.pdf", "application/pdf")

    elif tid == "split":
        f = st.file_uploader("Select a PDF file", type="pdf")
        if f:
            raw = f.read()
            total = len(fitz.open(stream=raw, filetype="pdf"))
            st.info(f"Total pages: **{total}**")
            rng = st.text_input("Pages to extract (e.g., `1-3, 5`)", value="1")
            if st.button("Split PDF"):
                try:
                    pages = parse_page_ranges(rng, total)
                    if not pages:
                        st.warning("No valid page numbers matched.")
                    else:
                        out = slice_pdf_by_pages(raw, pages, keep_order=True)
                        st.success(f"Extracted {len(pages)} page(s)!")
                        st.download_button("⬇️ Download Split PDF", out, "split.pdf", "application/pdf")
                except ValueError:
                    st.error("Use valid numbers and dashes like `1-3, 5`.")

    elif tid == "rotate":
        f = st.file_uploader("Select a PDF file", type="pdf")
        angle = st.selectbox("Clockwise rotation angle", [90, 180, 270])
        if f and st.button("Rotate PDF"):
            out = rotate_pdf(f.read(), angle)
            st.success(f"Rotated all pages by {angle}°!")
            st.download_button("⬇️ Download Rotated PDF", out, "rotated.pdf", "application/pdf")

    elif tid == "compress":
        f = st.file_uploader("Select a PDF file to compress", type="pdf")
        level = st.radio(
            "Compression level",
            ["low", "medium", "high"],
            index=1,
            format_func=lambda x: {
                "low": "Extreme Compression (Smallest file, lower image DPI)",
                "medium": "Recommended Compression (Balanced size & quality)",
                "high": "Light Compression (High quality, moderate size reduction)",
            }[x],
        )
        if f and st.button("Compress PDF"):
            raw = f.read()
            with st.spinner("Compressing PDF..."):
                out = compress_pdf(raw, level)
            orig_kb, new_kb = len(raw) / 1024, len(out) / 1024
            saved = max(0, (1 - new_kb / orig_kb) * 100)
            st.success(f"Done! Reduced from **{orig_kb:.1f} KB** → **{new_kb:.1f} KB** ({saved:.0f}% smaller)")
            st.download_button("⬇️ Download Compressed PDF", out, "compressed.pdf", "application/pdf")

    elif tid == "img2pdf":
        imgs = st.file_uploader("Upload one or more images", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
        if imgs and st.button("Convert Images to PDF"):
            out = images_to_pdf([i.read() for i in imgs])
            st.success(f"Converted {len(imgs)} image(s) to PDF!")
            st.download_button("⬇️ Download PDF", out, "images.pdf", "application/pdf")

    elif tid in ("word2pdf", "ppt2pdf", "excel2pdf"):
        ext_map = {
            "word2pdf": (["doc", "docx"], "Word document"),
            "ppt2pdf": (["ppt", "pptx"], "PowerPoint presentation"),
            "excel2pdf": (["xls", "xlsx"], "Excel spreadsheet"),
        }
        exts, label = ext_map[tid]
        doc_file = st.file_uploader(f"Upload your {label}", type=exts)
        if doc_file and st.button("Convert to PDF"):
            with st.spinner("Converting to PDF..."):
                try:
                    out = office_to_pdf(doc_file.read(), doc_file.name)
                    out_name = doc_file.name.rsplit(".", 1)[0] + ".pdf"
                    st.success("Converted successfully!")
                    st.download_button("⬇️ Download PDF", out, out_name, "application/pdf")
                except Exception as e:
                    st.error(str(e))

    elif tid == "smart_extract":
        f = st.file_uploader("Upload a PDF", type="pdf")
        topic = st.text_input("Topic to extract (e.g., 'neural networks' or 'payment terms')")
        num_pages = st.slider("Number of matching pages to extract", 1, 10, 3)
        if f and topic and st.button("Extract Matching Pages"):
            if not api_key:
                st.error("AI service is temporarily unavailable (server API key not configured).")
            else:
                with st.spinner("Finding best matching pages..."):
                    raw = f.read()
                    pages = extract_pages_text(raw)
                    if not pages:
                        st.error("No selectable text found (this PDF may be a scanned image).")
                    else:
                        matched = find_relevant_pages(pages, topic, api_key, top_k=min(num_pages, len(pages)))
                        out = slice_pdf_by_pages(raw, matched)
                        st.success(f"Best matches found on pages: {sorted(matched)}")
                        st.download_button("⬇️ Download Extracted PDF", out, "extracted_topic.pdf", "application/pdf")

    elif tid == "ask":
        f = st.file_uploader("Upload a PDF", type="pdf")
        question = st.text_input("Ask anything about this document")
        if f and question and st.button("Ask PDF"):
            if not api_key:
                st.error("AI service is temporarily unavailable (server API key not configured).")
            else:
                with st.spinner("Searching document and generating cited answer..."):
                    pages = extract_pages_text(f.read())
                    if not pages:
                        st.error("No selectable text found in this PDF.")
                    else:
                        chunks = chunk_pages(pages)
                        answer, sources = ask_pdf_with_citations(chunks, question, api_key)
                        st.markdown("### Answer")
                        st.write(answer)
                        with st.expander("View Retrieved Source Chunks"):
                            for s in sources:
                                st.markdown(f"**Page {s['page']}:** {s['text'][:300]}...")
