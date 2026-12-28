import os
from enum import Enum
from PIL import ImageFont
from view_constants import ViewConstants
from render_text import TextRenderer
from file_manager import FileManager
from helpers import draw_rect, draw_bg_cutout_rect, _measure_text
from pdf_manager import load_pdf_page_texture, draw_pdf_page
from scrollbar import ScrollBar

class PdfViewConstants(Enum):
    """Shared constants for PDF manipulation views."""
    BTN_X_OFFSET = 61
    BTN_Y_OFFSET = 100
    BTN_WIDTH = 160
    BTN_HEIGHT = 38
    BTN_COLOR = (21/255, 101/255, 192/255, 1)  # Blue (0-1 RGBA for draw_rect)
    BTN_TEXT_COLOR = (255, 255, 255, 255)      # White (0-255 RGBA for TextRenderer)

    TEXT_COLOR = (45, 55, 72, 255)
    FONT_SIZE = 13

    # Thumbnail grid
    GRID_START_Y_OFFSET = 160
    GRID_MARGIN_X = 40
    GRID_COLUMNS = 4            # Fits 4 thumbnails cleanly in 824px card width
    THUMB_WIDTH = 150
    THUMB_HEIGHT = 200
    THUMB_GAP_X = 24
    THUMB_GAP_Y = 54            # Extra vertical space for captions (and reorder buttons)
    CAROUSEL_ZOOM = 0.5


class PdfViewBase:
    """Base class for views that select PDFs and display them in a carousel."""

    def __init__(self, background=None, allow_multiple: bool = False,
                 btn_label: str = "Select PDF",
                 dialog_title: str = "Select a PDF file"):
        self.background = background
        self.scroll_offset = 0
        self.allow_multiple = allow_multiple
        self.btn_label = btn_label
        self.dialog_title = dialog_title

        self.text_renderer = TextRenderer()
        self.font = ImageFont.truetype(ViewConstants.FONT_TYPE.value, PdfViewConstants.FONT_SIZE.value)
        self.file_manager = FileManager()

        self.btn_x = ViewConstants.CARD_X.value + PdfViewConstants.BTN_X_OFFSET.value
        self.btn_y = ViewConstants.CARD_Y.value + PdfViewConstants.BTN_Y_OFFSET.value
        self.btn_w = PdfViewConstants.BTN_WIDTH.value
        self.btn_h = PdfViewConstants.BTN_HEIGHT.value

        # Shared thumbnail grid state: path -> (tex_id, img_w, img_h)
        self.thumbnails = {}
        self.scrollbar = ScrollBar(self)

    def get_data(self):
        return None




    def _point_in_rect(self, x: float, y: float, rect) -> bool:
        if rect is None:
            return False
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def _load_missing_thumbnails(self):
        """Render and cache the first page of any newly selected PDFs."""
        for path in self.file_manager.selected_files:
            if path not in self.thumbnails:
                self.thumbnails[path] = load_pdf_page_texture(
                    path,
                    page_index=0,
                    zoom=PdfViewConstants.CAROUSEL_ZOOM.value,
                )

    def _draw_select_button(self):
        draw_bg_cutout_rect(
            self.background,
            self.btn_x,
            self.btn_y,
            self.btn_w,
            self.btn_h,
        )

        label_w, label_h = _measure_text(self.btn_label, self.font)
        label_x = self.btn_x + (self.btn_w - label_w) // 2
        label_y = self.btn_y + (self.btn_h - label_h) // 2

        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            self.btn_label,
            label_x,
            label_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=PdfViewConstants.BTN_TEXT_COLOR.value,
        )

    def _draw_arrow_button(self, rect, label: str):
        rx, ry, rw, rh = rect
        draw_rect(rx, ry, rw, rh, PdfViewConstants.BTN_COLOR.value)
        label_w, label_h = _measure_text(label, self.font)
        label_x = rx + (rw - label_w) // 2
        label_y = ry + (rh - label_h) // 2
        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            label,
            label_x,
            label_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=PdfViewConstants.BTN_TEXT_COLOR.value,
        )

    def _get_thumbnail_pos(self, index: int) -> tuple[float, float]:
        """Return the (x, y) top-left position for the thumbnail at `index`."""
        cols = PdfViewConstants.GRID_COLUMNS.value
        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value
        gap_x = PdfViewConstants.THUMB_GAP_X.value
        gap_y = PdfViewConstants.THUMB_GAP_Y.value

        row_width = cols * thumb_w + (cols - 1) * gap_x
        start_x = ViewConstants.CARD_X.value + (ViewConstants.CARD_WIDTH.value - row_width) // 2
        start_y = ViewConstants.CARD_Y.value + PdfViewConstants.GRID_START_Y_OFFSET.value

        row = index // cols
        col = index % cols
        return start_x + col * (thumb_w + gap_x), start_y + row * (thumb_h + gap_y)

    def _draw_carousel(self):
        files = self.file_manager.selected_files
        if not files:
            return

        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value

        for i, path in enumerate(files):
            thumb_x, thumb_y = self._get_thumbnail_pos(i)

            draw_rect(thumb_x - 2, thumb_y - 2, thumb_w + 4, thumb_h + 4, (0.85, 0.87, 0.90, 1.0))
            draw_rect(thumb_x, thumb_y, thumb_w, thumb_h, (1.0, 1.0, 1.0, 1.0))

            thumb_data = self.thumbnails.get(path)
            if thumb_data is not None:
                tex_id, img_w, img_h = thumb_data
                scale = min(thumb_w / img_w, thumb_h / img_h)
                draw_w = img_w * scale
                draw_h = img_h * scale
                draw_x = thumb_x + (thumb_w - draw_w) / 2
                draw_y = thumb_y + (thumb_h - draw_h) / 2
                draw_pdf_page(tex_id, img_w, img_h, draw_x, draw_y, thumb_w, thumb_h)

            name = os.path.basename(path)
            if len(name) > 18:
                name = name[:15] + "..."
            caption = f"{i + 1}. {name}"
            cap_w, _ = _measure_text(caption, self.font)
            cap_x = thumb_x + (thumb_w - cap_w) // 2
            self.text_renderer.font = self.font
            self.text_renderer.draw_text_over_image(
                caption,
                cap_x,
                thumb_y + thumb_h + 10,
                ViewConstants.WINDOW_WIDTH.value,
                ViewConstants.WINDOW_HEIGHT.value,
                color=PdfViewConstants.TEXT_COLOR.value,
            )

    def handle_select_button_click(self, x: float, y: float) -> bool:
        btn_rect = (self.btn_x, self.btn_y, self.btn_w, self.btn_h)
        if not self._point_in_rect(x, y, btn_rect):
            return False

        if self.allow_multiple:
            self.file_manager.open_multiple_file_dialog(title=self.dialog_title)
        else:
            self.file_manager.open_single_file_dialog(title=self.dialog_title)

        self.on_files_selected()
        return True

    def on_files_selected(self):
        self._load_missing_thumbnails()

    def draw(self):
        self._draw_select_button()
        self._draw_carousel()

    def handle_click(self, x: float, y: float) -> str:
        self.handle_select_button_click(x, y)
        return None

    def handle_mouse_move(self, x: float, y: float):
        pass

    def handle_scroll(self, yoffset: float):
        _, max_scroll = self._get_scroll_metrics()
        self.scroll_offset = max(0, min(max_scroll, self.scroll_offset - yoffset * 30))
        

    def handle_key(self, key, scancode, action, mods, window=None):
        pass



    def _get_scroll_metrics(self) -> tuple[float, float]:
        """Return (content_height, max_scroll) for the thumbnail grid."""
        files = self.file_manager.selected_files
        if not files:
            return 0, 0

        cols = PdfViewConstants.GRID_COLUMNS.value
        rows = (len(files) + cols - 1) // cols
        content_height = (
            PdfViewConstants.GRID_START_Y_OFFSET.value
            + rows * (PdfViewConstants.THUMB_HEIGHT.value + PdfViewConstants.THUMB_GAP_Y.value)
        )
        max_scroll = max(0, content_height - ViewConstants.CARD_HEIGHT.value)
        return content_height, max_scroll


    def get_content_height(self) -> float:
        content_height, _ = self._get_scroll_metrics()
        return content_height