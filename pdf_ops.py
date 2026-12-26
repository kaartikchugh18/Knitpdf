import io
import os
import shutil
import subprocess
import tempfile
import fitz  # PyMuPDF
from google import genai
from google.genai import types
from PIL import Image
import streamlit as st

@st.cache_data(show_spinner=False)
def _ocr_page_with_gemini(png_bytes: bytes, api_key: str) -> str:
    """Uses Gemini 2.5 Flash vision to extract text from a scanned PDF page image."""
    if not api_key:
        return ""
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
            "Extract all readable text from this scanned document page accurately. Return only the extracted text without extra commentary.",
        ],
    )
    return (response.text or "").strip()

def extract_pages_text(pdf_bytes: bytes, api_key: str = "") -> list[dict]:
    """Extracts text page-by-page, automatically using Gemini Vision OCR on scanned pages."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text("text").strip()
        if len(text) < 20 and api_key:  # Scanned/image-only page fallback
            pix = page.get_pixmap(dpi=150)
            text = _ocr_page_with_gemini(pix.tobytes("png"), api_key)
        if text:
            pages.append({"page": i + 1, "text": text})
    return pages

def merge_pdfs(pdf_bytes_list: list[bytes]) -> bytes:
    """Merges multiple PDF files into one single PDF."""
    merged = fitz.open()
    for b in pdf_bytes_list:
        src = fitz.open(stream=b, filetype="pdf")
        merged.insert_pdf(src)
    return merged.tobytes()

def slice_pdf_by_pages(pdf_bytes: bytes, page_numbers: list[int], keep_order: bool = False) -> bytes:
    """Creates a new PDF containing only the selected 1-based page numbers."""
    src = fitz.open(stream=pdf_bytes, filetype="pdf")
    out = fitz.open()
    targets = page_numbers if keep_order else sorted(set(page_numbers))
    for p in targets:
        if 1 <= p <= len(src):
            out.insert_pdf(src, from_page=p - 1, to_page=p - 1)
    return out.tobytes()

def parse_page_ranges(range_str: str, max_pages: int) -> list[int]:
    """Converts strings like '1-3, 5, 8-10' into a validated list of 1-based page numbers."""
    pages = []
    for part in range_str.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start, end = int(start_s.strip()), int(end_s.strip())
            pages.extend(range(max(1, start), min(max_pages, end) + 1))
        else:
            p = int(part)
            if 1 <= p <= max_pages:
                pages.append(p)
    return pages

def rotate_pdf(pdf_bytes: bytes, angle: int) -> bytes:
    """Rotates all pages in a PDF by 90, 180, or 270 degrees clockwise."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    for page in doc:
        page.set_rotation((page.rotation + angle) % 360)
    return doc.tobytes()

def compress_pdf(pdf_bytes: bytes, quality: str = "medium") -> bytes:
    """Compresses PDF streams and downsamples embedded images."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    dpi_map = {"low": 72, "medium": 110, "high": 150}
    jpeg_q = {"low": 50, "medium": 70, "high": 85}
    target_dpi = dpi_map.get(quality, 110)
    q = jpeg_q.get(quality, 70)

    seen_xrefs = set()
    for page in doc:
        for img in page.get_images(full=True):
            xref = img[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            base = doc.extract_image(xref)
            if not base or base.get("smask", 0) > 0:
                continue
            pil_img = Image.open(io.BytesIO(base["image"])).convert("RGB")
            w, h = pil_img.size
            if max(w, h) > target_dpi * 11:
                scale = (target_dpi * 11) / max(w, h)
                pil_img = pil_img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            pil_img.save(buf, format="JPEG", quality=q, optimize=True)
            if len(buf.getvalue()) < len(base["image"]):
                page.replace_image(xref, stream=buf.getvalue())

    return doc.tobytes(garbage=4, deflate=True, clean=True)

def images_to_pdf(image_bytes_list: list[bytes]) -> bytes:
    """Combines one or more JPG/PNG/WebP images into a single PDF."""
    out = fitz.open()
    for img_bytes in image_bytes_list:
        pil_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        buf = io.BytesIO()
        pil_img.save(buf, format="JPEG", quality=90)
        img_doc = fitz.open("jpeg", buf.getvalue())
        rect = img_doc[0].rect
        page = out.new_page(width=rect.width, height=rect.height)
        page.insert_image(rect, stream=buf.getvalue())
    return out.tobytes()

def office_to_pdf(file_bytes: bytes, filename: str) -> bytes:
    """Converts Word (.doc/.docx), PowerPoint (.ppt/.pptx), or Excel (.xls/.xlsx) to PDF via LibreOffice."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        win_path = r"C:\Program Files\LibreOffice\program\soffice.exe"
        if os.path.exists(win_path):
            soffice = win_path
    if not soffice:
        raise RuntimeError(
            "LibreOffice is required for Office-to-PDF conversion. "
            "Install free LibreOffice locally or deploy to Streamlit Cloud (where packages.txt installs it automatically)."
        )

    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, filename)
        with open(in_path, "wb") as f:
            f.write(file_bytes)
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", tmpdir, in_path],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        out_name = os.path.splitext(filename)[0] + ".pdf"
        out_path = os.path.join(tmpdir, out_name)
        with open(out_path, "rb") as f:
            return f.read()
