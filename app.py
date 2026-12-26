import hashlib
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
    page_title="KnitPDF | Online PDF Tools & AI RAG Assistant",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- AUTHENTIC ILOVEPDF-STYLE CSS ---
st.markdown("""
<style>
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Soft light-gray canvas like iLovePDF */
    .stApp {
        background-color: #f5f5fa;
    }

    /* Hide sidebar & default Streamlit chrome */
    [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
    #MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }

    .block-container {
        max-width: 1220px;
        padding-top: 0.75rem;
        padding-bottom: 3rem;
    }

    /* Top White Navigation Bar */
    .top-navbar {
        background: #ffffff;
        border-bottom: 1px solid #e5e7eb;
        padding: 0.85rem 1.75rem;
        border-radius: 12px;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 1.5rem;
    }
    .brand-logo {
        font-size: 1.65rem;
        font-weight: 800;
        letter-spacing: -0.5px;
        color: #1f2937;
    }
    .brand-logo .knit { color: #1f2937; }
    .brand-logo .heart { color: #e5322d; margin: 0 2px; }
    .brand-logo .pdf { color: #e5322d; }
    .nav-tagline {
        font-size: 0.85rem;
        font-weight: 600;
        color: #6b7280;
        background: #f3f4f6;
        padding: 5px 12px;
        border-radius: 999px;
    }

    /* Hero Section */
    .hero-section {
        text-align: center;
        padding: 1rem 1rem 1.5rem 1rem;
    }
    .hero-heading {
        font-size: 2.4rem;
        font-weight: 800;
        color: #2d3142;
        line-height: 1.2;
        margin-bottom: 0.6rem;
    }
    .hero-subtitle {
        font-size: 1.12rem;
        font-weight: 400;
        color: #5c6070;
        max-width: 760px;
        margin: 0 auto;
        line-height: 1.5;
    }

    /* iLovePDF Square Tool Cards */
    .ilove-card {
        background: #ffffff;
        border: 1px solid #ececf1;
        border-radius: 10px;
        padding: 1.4rem 1.25rem 1.1rem 1.25rem;
        box-shadow: 0 2px 6px rgba(20, 20, 40, 0.04);
        transition: all 0.18s ease;
        height: 205px;
        margin-bottom: 10px;
        position: relative;
    }
    .ilove-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 24px rgba(20, 20, 40, 0.09);
        border-color: #d1d5db;
    }
    .icon-badge {
        width: 48px;
        height: 48px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.55rem;
        margin-bottom: 0.9rem;
    }
    .card-title {
        font-size: 1.12rem;
        font-weight: 700;
        color: #2d3142;
        margin-bottom: 0.4rem;
    }
    .card-desc {
        font-size: 0.86rem;
        color: #6e7285;
        line-height: 1.45;
    }
    .new-pill {
        position: absolute;
        top: 14px;
        right: 14px;
        background: #fff1f0;
        color: #e5322d;
        border: 1px solid #ffccc7;
        font-size: 0.68rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        text-transform: uppercase;
    }

    /* Primary iLovePDF Red Action Buttons (including Form submit buttons) */
    div.stButton > button, div.stFormSubmitButton > button {
        background-color: #e5322d;
        color: #ffffff;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.92rem;
        padding: 0.55rem 1.1rem;
        width: 100%;
        box-shadow: 0 2px 6px rgba(229, 50, 45, 0.25);
        transition: background-color 0.15s ease;
    }
    div.stButton > button:hover, div.stFormSubmitButton > button:hover {
        background-color: #c8231e;
        color: #ffffff;
    }

    /* Workspace Container */
    .workspace-header {
        text-align: center;
        padding: 0.5rem 0 1.2rem 0;
    }
    .workspace-title {
        font-size: 2rem;
        font-weight: 800;
        color: #2d3142;
    }
    .workspace-sub {
        font-size: 1.02rem;
        color: #6e7285;
    }

    /* Styled File Dropzone */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #ffffff;
        border: 2px dashed #e5322d;
        border-radius: 14px;
        padding: 2rem 1.5rem;
    }

    /* Footer */
    .custom-footer {
        text-align: center;
        color: #8c90a0;
        font-size: 0.85rem;
        margin-top: 3rem;
        padding-top: 1.2rem;
        border-top: 1px solid #e5e7eb;
    }
</style>
""", unsafe_allow_html=True)

# Load API key silently from server secrets
api_key = ""
try:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    api_key = ""

TOOLS = [
    {
        "id": "ask", "cat": "AI & OCR", "icon": "💬", "bg": "#fee2e2", "badge": "AI + OCR",
        "title": "Ask PDF",
        "desc": "Chat with digital or scanned PDFs and get cited [Page X] answers instantly.",
    },
    {
        "id": "smart_extract", "cat": "AI & OCR", "icon": "🧠", "bg": "#fce7f3", "badge": "AI RAG",
        "title": "Smart Topic Extract",
        "desc": "Type any topic—AI finds the matching pages and builds a new PDF.",
    },
    {
        "id": "merge", "cat": "Organize", "icon": "🔗", "bg": "#ffedd5", "badge": "",
        "title": "Merge PDF",
        "desc": "Combine PDFs in the order you want with the easiest PDF merger available.",
    },
    {
        "id": "split", "cat": "Organize", "icon": "✂️", "bg": "#fef3c7", "badge": "",
        "title": "Split PDF",
        "desc": "Separate one page or a whole set for easy conversion into independent PDF files.",
    },
    {
        "id": "compress", "cat": "Optimize", "icon": "🗜️", "bg": "#dcfce7", "badge": "",
        "title": "Compress PDF",
        "desc": "Reduce file size while optimizing for maximal PDF quality.",
    },
    {
        "id": "rotate", "cat": "Organize", "icon": "🔄", "bg": "#e0e7ff", "badge": "",
        "title": "Rotate PDF",
        "desc": "Rotate your PDFs the way you need them. Rotate multiple pages at once.",
    },
    {
        "id": "img2pdf", "cat": "Convert", "icon": "🖼️", "bg": "#fef9c3", "badge": "",
        "title": "JPG to PDF",
        "desc": "Convert JPG, PNG, and WebP images to PDF in seconds. Easily adjust orientation.",
    },
    {
        "id": "word2pdf", "cat": "Convert", "icon": "📝", "bg": "#dbeafe", "badge": "",
        "title": "Word to PDF",
        "desc": "Make DOC and DOCX files easy to read by converting them to PDF.",
    },
    {
        "id": "ppt2pdf", "cat": "Convert", "icon": "📊", "bg": "#ffedd5", "badge": "",
        "title": "PowerPoint to PDF",
        "desc": "Make PPT and PPTX slideshows easy to view by converting them to PDF.",
    },
    {
        "id": "excel2pdf", "cat": "Convert", "icon": "📈", "bg": "#dcfce7", "badge": "",
        "title": "Excel to PDF",
        "desc": "Make EXCEL spreadsheets easy to read by converting them to PDF.",
    },
]

if "active_tool" not in st.session_state:
    st.session_state.active_tool = None
if "selected_cat" not in st.session_state:
    st.session_state.selected_cat = "All"
if "qa_doc_hash" not in st.session_state:
    st.session_state.qa_doc_hash = None
if "qa_chunks" not in st.session_state:
    st.session_state.qa_chunks = []
if "qa_messages" not in st.session_state:
    st.session_state.qa_messages = []

# --- TOP NAVIGATION BAR ---
st.markdown('<div class="top-navbar"><div class="brand-logo"><span class="knit">Knit</span><span class="heart">❤️</span><span class="pdf">PDF</span></div><div class="nav-tagline">100% Free • Fast PDF Engine + AI RAG & OCR</div></div>', unsafe_allow_html=True)

# --- HOME VIEW: ILOVEPDF GRID ---
if st.session_state.active_tool is None:
    st.markdown('<div class="hero-section"><div class="hero-heading">Every tool you need to work with PDFs in one place</div><div class="hero-subtitle">Every tool you need to use PDFs, at your fingertips. All are 100% FREE and easy to use! Merge, split, compress, convert Office files & images, or chat with scanned PDFs using AI.</div></div>', unsafe_allow_html=True)

    categories = ["All", "AI & OCR", "Organize", "Optimize", "Convert"]
    cat_cols = st.columns([1.2, 1, 1, 1, 1, 1, 1.2])
    for i, cat in enumerate(categories):
        with cat_cols[i + 1]:
            if st.button(cat, key=f"cat_{cat}"):
                st.session_state.selected_cat = cat
                st.rerun()

    st.write("")
    filtered_tools = (
        TOOLS if st.session_state.selected_cat == "All"
        else [t for t in TOOLS if t["cat"] == st.session_state.selected_cat]
    )

    cols_per_row = 4
    for row_start in range(0, len(filtered_tools), cols_per_row):
        cols = st.columns(cols_per_row, gap="medium")
        for idx, tool in enumerate(filtered_tools[row_start : row_start + cols_per_row]):
            with cols[idx]:
                badge_html = f'<span class="new-pill">{tool["badge"]}</span>' if tool["badge"] else ""
                card_html = (
                    f'<div class="ilove-card">'
                    f'{badge_html}'
                    f'<div class="icon-badge" style="background-color: {tool["bg"]};">{tool["icon"]}</div>'
                    f'<div class="card-title">{tool["title"]}</div>'
                    f'<div class="card-desc">{tool["desc"]}</div>'
                    f'</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)
                if st.button(f"Select {tool['title']}", key=f"btn_{tool['id']}"):
                    st.session_state.active_tool = tool["id"]
                    st.rerun()
        st.write("")

# --- ACTIVE TOOL WORKSPACE ---
else:
    tool_info = next(t for t in TOOLS if t["id"] == st.session_state.active_tool)

    nav_left, nav_mid, nav_right = st.columns([1.2, 4.6, 1.2])
    with nav_left:
        if st.button("← Back to All Tools"):
            st.session_state.active_tool = None
            st.rerun()

    st.markdown(f'<div class="workspace-header"><div class="workspace-title">{tool_info["icon"]} {tool_info["title"]}</div><div class="workspace-sub">{tool_info["desc"]}</div></div>', unsafe_allow_html=True)

    _, center_col, _ = st.columns([1, 2.6, 1])
    with center_col:
        tid = tool_info["id"]

        if tid == "merge":
            files = st.file_uploader("Select PDF files", type="pdf", accept_multiple_files=True)
            if files and len(files) >= 2 and st.button("Merge PDF →"):
                out = merge_pdfs([f.read() for f in files])
                st.success(f"Combined {len(files)} PDFs successfully!")
                st.download_button("⬇️ Download Merged PDF", out, "knitpdf_merged.pdf", "application/pdf", use_container_width=True)

        elif tid == "split":
            f = st.file_uploader("Select PDF file", type="pdf")
            if f:
                raw = f.read()
                total = len(fitz.open(stream=raw, filetype="pdf"))
                st.info(f"Document loaded: **{total} pages**")
                with st.form("split_form"):
                    rng = st.text_input("Pages to extract (e.g., `1-3, 5`)", value="1")
                    submitted = st.form_submit_button("Split PDF →")
                if submitted:
                    try:
                        pages = parse_page_ranges(rng, total)
                        if not pages:
                            st.warning("No valid page numbers matched.")
                        else:
                            out = slice_pdf_by_pages(raw, pages, keep_order=True)
                            st.success(f"Extracted {len(pages)} page(s)!")
                            st.download_button("⬇️ Download Split PDF", out, "knitpdf_split.pdf", "application/pdf", use_container_width=True)
                    except ValueError:
                        st.error("Use valid numbers and dashes like `1-3, 5`.")

        elif tid == "rotate":
            f = st.file_uploader("Select PDF file", type="pdf")
            if f:
                angle = st.selectbox("Clockwise rotation angle", [90, 180, 270])
                if st.button("Rotate PDF →"):
                    out = rotate_pdf(f.read(), angle)
                    st.success(f"Rotated all pages by {angle}°!")
                    st.download_button("⬇️ Download Rotated PDF", out, "knitpdf_rotated.pdf", "application/pdf", use_container_width=True)

        elif tid == "compress":
            f = st.file_uploader("Select PDF file", type="pdf")
            if f:
                level = st.radio(
                    "Compression level",
                    ["low", "medium", "high"],
                    index=1,
                    format_func=lambda x: {
                        "low": "Extreme Compression (Less quality, high compression)",
                        "medium": "Recommended Compression (Good quality, good compression)",
                        "high": "Less Compression (High quality, less compression)",
                    }[x],
                )
                if st.button("Compress PDF →"):
                    raw = f.read()
                    with st.spinner("Compressing PDF..."):
                        out = compress_pdf(raw, level)
                    orig_kb, new_kb = len(raw) / 1024, len(out) / 1024
                    saved = max(0, (1 - new_kb / orig_kb) * 100)
                    st.success(f"Your PDF is now **{saved:.0f}% smaller** ({orig_kb:.1f} KB → {new_kb:.1f} KB)")
                    st.download_button("⬇️ Download Compressed PDF", out, "knitpdf_compressed.pdf", "application/pdf", use_container_width=True)

        elif tid == "img2pdf":
            imgs = st.file_uploader("Select JPG, PNG, or WebP images", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
            if imgs and st.button("Convert to PDF →"):
                out = images_to_pdf([i.read() for i in imgs])
                st.success(f"Converted {len(imgs)} image(s) to PDF!")
                st.download_button("⬇️ Download PDF", out, "knitpdf_images.pdf", "application/pdf", use_container_width=True)

        elif tid in ("word2pdf", "ppt2pdf", "excel2pdf"):
            ext_map = {
                "word2pdf": (["doc", "docx"], "WORD files"),
                "ppt2pdf": (["ppt", "pptx"], "POWERPOINT files"),
                "excel2pdf": (["xls", "xlsx"], "EXCEL files"),
            }
            exts, label = ext_map[tid]
            doc_file = st.file_uploader(f"Select {label}", type=exts)
            if doc_file and st.button("Convert to PDF →"):
                with st.spinner("Converting document to PDF..."):
                    try:
                        out = office_to_pdf(doc_file.read(), doc_file.name)
                        out_name = doc_file.name.rsplit(".", 1)[0] + ".pdf"
                        st.success("Converted successfully!")
                        st.download_button("⬇️ Download PDF", out, out_name, "application/pdf", use_container_width=True)
                    except Exception as e:
                        st.error(str(e))

        elif tid == "smart_extract":
            f = st.file_uploader("Select PDF file (supports scanned PDFs)", type="pdf")
            if f:
                with st.form("smart_extract_form"):
                    topic = st.text_input("Topic to extract (press Enter to run)", placeholder="e.g., neural networks or invoice summary")
                    num_pages = st.slider("Number of matching pages to extract", 1, 10, 3)
                    submitted = st.form_submit_button("Extract Matching Pages →")
                if submitted:
                    if not topic.strip():
                        st.warning("Please enter a topic first.")
                    elif not api_key:
                        st.error("AI service is temporarily unavailable.")
                    else:
                        with st.spinner("Scanning & finding best matching pages..."):
                            raw = f.read()
                            pages = extract_pages_text(raw, api_key)
                            if not pages:
                                st.error("Could not extract any readable text from this PDF.")
                            else:
                                matched = find_relevant_pages(pages, topic, api_key, top_k=min(num_pages, len(pages)))
                                out = slice_pdf_by_pages(raw, matched)
                                st.success(f"Best matches found on pages: {sorted(matched)}")
                                st.download_button("⬇️ Download Extracted PDF", out, "knitpdf_extracted.pdf", "application/pdf", use_container_width=True)

        elif tid == "ask":
            f = st.file_uploader("Select PDF file (supports scanned PDFs)", type="pdf")
            if f:
                if not api_key:
                    st.error("AI service is temporarily unavailable.")
                else:
                    raw = f.read()
                    doc_hash = hashlib.sha256(raw).hexdigest()

                    # Automatically index the PDF right on upload
                    if st.session_state.qa_doc_hash != doc_hash:
                        with st.spinner("Reading document & preparing AI index (with OCR if scanned)..."):
                            pages = extract_pages_text(raw, api_key)
                            st.session_state.qa_doc_hash = doc_hash
                            st.session_state.qa_chunks = chunk_pages(pages) if pages else []
                            st.session_state.qa_messages = []

                    if not st.session_state.qa_chunks:
                        st.error("Could not extract any readable text from this PDF.")
                    else:
                        st.success(f"✅ **{f.name}** is ready — type your question below and press **Enter**!")

                        # Render chat history
                        for msg in st.session_state.qa_messages:
                            with st.chat_message(msg["role"]):
                                st.markdown(msg["content"])
                                if msg.get("sources"):
                                    with st.expander("View Retrieved Source Chunks"):
                                        for s in msg["sources"]:
                                            st.markdown(f"**Page {s['page']}:** {s['text'][:300]}...")

                        # Instant Enter-to-send chat bar
                        prompt = st.chat_input("Ask anything about this PDF and press Enter...")
                        if prompt:
                            st.session_state.qa_messages.append({"role": "user", "content": prompt})
                            with st.chat_message("user"):
                                st.markdown(prompt)

                            with st.chat_message("assistant"):
                                with st.spinner("Searching document..."):
                                    answer, sources = ask_pdf_with_citations(st.session_state.qa_chunks, prompt, api_key)
                                    st.markdown(answer)
                                    with st.expander("View Retrieved Source Chunks"):
                                        for s in sources:
                                            st.markdown(f"**Page {s['page']}:** {s['text'][:300]}...")
                            st.session_state.qa_messages.append({
                                "role": "assistant",
                                "content": answer,
                                "sources": sources,
                            })

st.markdown('<div class="custom-footer">© 2026 KnitPDF • Built with PyMuPDF, LibreOffice & Gemini RAG</div>', unsafe_allow_html=True)
