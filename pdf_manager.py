import pymupdf
import numpy as np
import gl_wrapper as gl
from helpers import draw_texture
from pathlib import Path


def load_pdf_page_texture(pdf_path: str, page_index: int = 0, zoom: float = 1.5):
    """Render one PDF page and upload it as an OpenGL texture.

    Returns (texture_id, width, height).
    Call this once when a file/page changes. not every frame inside draw().
    """
    doc = pymupdf.open(pdf_path)
    try:
        page = doc[page_index]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True)

        # Convert pixmap bytes to an RGBA numpy array and flip vertically
        # to match the UV orientation used by helpers.draw_texture()
        img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 4)
        img_array = np.flipud(img_array)

        texture_id = gl.load_texture_from_array(img_array)
        return texture_id, pix.width, pix.height
    finally:
        doc.close()


def draw_pdf_page(texture_id: int, img_w: int, img_h: int,
                  x: float, y: float, max_w: float, max_h: float):
    """Draw a loaded PDF page texture, scaled to fit inside (max_w, max_h)."""
    scale = min(max_w / img_w, max_h / img_h)
    draw_w = img_w * scale
    draw_h = img_h * scale

    draw_texture(texture_id, x, y, draw_w, draw_h)


def merge_pdfs(pdf_paths: list[str], output_path: str) -> str:
    """Merge multiple PDF files in order and save to output_path."""
    if len(pdf_paths) < 2:
        raise ValueError("Select at least two PDF files to merge.")

    merged = pymupdf.open()
    try:
        for path in pdf_paths:
            with pymupdf.open(path) as doc:
                merged.insert_pdf(doc)
        merged.save(output_path)
        return output_path
    finally:
        merged.close()


def split_pdfs(pdf_path, output_path, page_numbers_to_split):
    base = Path(output_path)
    output_files = []

    with pymupdf.open(pdf_path) as doc:
        total_pages = len(doc)

        split_points = sorted({
            p for p in page_numbers_to_split if 1 <= p < total_pages
        })
        boundaries = split_points + [total_pages]

        start_page = 0
        for idx, end_page_1based in enumerate(boundaries, start=1):
            end_page = end_page_1based - 1
            outfile = base.with_name(f"{base.stem}_{idx}{base.suffix or '.pdf'}")

            with pymupdf.open() as split_doc:
                split_doc.insert_pdf(doc, from_page=start_page, to_page=end_page)
                split_doc.save(outfile)

            output_files.append(str(outfile))
            start_page = end_page + 1

    return output_files


def load_all_pdf_page_textures(pdf_path: str, zoom: float = 0.5) -> list[tuple[int, int, int]]:
    """Render every page of a PDF once and return [(texture_id, w, h), ...]."""
    textures = []
    with pymupdf.open(pdf_path) as doc:
        for page in doc:
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True)
            img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 4)
            img_array = np.flipud(img_array)
            tex_id = gl.load_texture_from_array(img_array)
            textures.append((tex_id, pix.width, pix.height))
    return textures


def rearrange_pdf(pdf_path: str, output_path: str, page_order: list[int]) -> str:
    """Save a copy of pdf_path with pages in the given 0-based page_order."""
    with pymupdf.open(pdf_path) as doc:
        doc.select(page_order)
        doc.save(output_path)
    return output_path
