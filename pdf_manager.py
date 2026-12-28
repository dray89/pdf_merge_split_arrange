import pymupdf
import numpy as np
import gl_wrapper as gl
from helpers import draw_texture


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
