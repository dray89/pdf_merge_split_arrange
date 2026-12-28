from enum import Enum
from view_constants import ViewConstants
from PIL import ImageFont
from render_text import TextRenderer
import os
from helpers import draw_rect, _measure_text
from file_manager import FileManager
from pdf_manager import load_pdf_page_texture, draw_pdf_page
import gl_wrapper as gl
from helpers import draw_rect, draw_bg_cutout_rect, _measure_text
from view_base_class import PdfViewBase, PdfViewConstants
import pymupdf 


class MergeConstants(Enum):
    BTN_LABEL = "Merge PDFs"
    BTN_GAP = 16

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
        self.merge_btn_x = self.btn_x + self.btn_w + MergeConstants.BTN_GAP.value
        self.merge_btn_y = self.btn_y
        self.merge_btn_w = self.btn_w
        self.merge_btn_h = self.btn_h

    def merge_pdfs(self): #needs to be ordered 
        # Note: older versions use `import fitz`
        return self.file_manager.merge()

    def _draw_merge_button(self):
        if not self.file_manager.selected_files:
            return

        if len(self.file_manager.selected_files) < 2:
            return 

        draw_bg_cutout_rect(
            self.background,
            self.merge_btn_x,
            self.merge_btn_y,
            self.merge_btn_w,
            self.merge_btn_h,
        )

        label = MergeConstants.BTN_LABEL.value
        label_w, label_h = _measure_text(label, self.font)
        label_x = self.merge_btn_x + (self.merge_btn_w - label_w) // 2
        label_y = self.merge_btn_y + (self.merge_btn_h - label_h) // 2

        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            label,
            label_x,
            label_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=PdfViewConstants.BTN_TEXT_COLOR.value,
        )

    def draw(self):
        super().draw()
        self._draw_merge_button()

    def handle_click(self, x: float, y: float) -> str:
        if len(self.file_manager.selected_files) >= 2:
            btn_rect = (self.merge_btn_x, self.merge_btn_y, self.merge_btn_w, self.merge_btn_h)
            if self._point_in_rect(x, y, btn_rect):
                self.merge_pdfs()
                return None

        return super().handle_click(x, y)