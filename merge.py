from enum import Enum
from view_constants import ViewConstants
from PIL import ImageFont
from render_text import TextRenderer
import os
from helpers import draw_rect, _measure_text
from file_manager import FileManager
from pdf_manager import load_pdf_page_texture, draw_pdf_page
import gl_wrapper as gl
from view_base_class import PdfViewBase
import pymupdf 
class Merge(PdfViewBase):
    """View for merging multiple PDF files into one."""

    def __init__(self, background=None):
        super().__init__(
            background=background,
            allow_multiple=True,
            btn_label="Select PDFs",
            dialog_title="Select PDF files to merge",
        )
        self.pdf_files = self.file_manager.selected_files

    def merge_pdfs(self): #needs to be ordered 
        # Note: older versions use `import fitz`
        return self.file_manager.merge()
