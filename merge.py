from enum import Enum
from view_constants import ViewConstants
from PIL import ImageFont
from render_text import TextRenderer
import os
from helpers import draw_rect, _measure_text
from file_manager import FileManager
from pdf_manager import load_pdf_page_texture, draw_pdf_page
import gl_wrapper as gl

class MergeConstants(Enum):
    """Merge view configuration constants."""
    TITLE_Y_OFFSET = 40
    START_X_OFFSET = 60

    BTN_X_OFFSET = 61
    BTN_Y_OFFSET = 100
    BTN_WIDTH = 160
    BTN_HEIGHT = 38
    BTN_COLOR = (21/255, 101/255, 192/255, 1)  # Blue (0-1 RGBA for draw_rect)
    BTN_TEXT_COLOR = (255, 255, 255, 255)      # White (0-255 RGBA for TextRenderer)
    BTN_LABEL = "Select PDFs"

    LIST_START_Y = 160
    LIST_LINE_HEIGHT = 24
    TEXT_COLOR = (45, 55, 72, 255)
    FONT_SIZE = 13

    CAROUSEL_Y_OFFSET = 180
    THUMB_WIDTH = 150
    THUMB_HEIGHT = 200
    THUMB_GAP = 24
    CAROUSEL_ZOOM = 0.5        # Lower zoom = faster load & less GPU memory
    VISIBLE_COUNT = 3          # How many PDFs show at once

    ARROW_SIZE = 36
    ARROW_GAP = 16

class Merge:
    """View for merging multiple PDF files into one."""

    def __init__(self, background=None):
        self.background = background
        self.scroll_offset = 0
        self.text_renderer = TextRenderer()
        self.font = ImageFont.truetype(ViewConstants.FONT_TYPE.value, MergeConstants.FONT_SIZE.value)

        self.btn_x = ViewConstants.CARD_X.value + MergeConstants.BTN_X_OFFSET.value
        self.btn_y = ViewConstants.CARD_Y.value + MergeConstants.BTN_Y_OFFSET.value
        self.btn_w = MergeConstants.BTN_WIDTH.value
        self.btn_h = MergeConstants.BTN_HEIGHT.value

        self.file_manager = FileManager()

        # Carousel state and cached thumbnail textures: path -> (tex_id, img_w, img_h)
        self.thumbnails = {}
        self.carousel_index = 0
        self.left_arrow_rect = None   # (x, y, w, h) when visible
        self.right_arrow_rect = None  # (x, y, w, h) when visible

    def get_data(self):
        return None

    def _load_missing_thumbnails(self):
        """Render and cache the first page of any newly selected PDFs."""
        for path in self.file_manager.selected_files:
            if path not in self.thumbnails:
                self.thumbnails[path] = load_pdf_page_texture(
                    path,
                    page_index=0,
                    zoom=MergeConstants.CAROUSEL_ZOOM.value,
                )

    def _point_in_rect(self, x: float, y: float, rect) -> bool:
        if rect is None:
            return False
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def _draw_arrow_button(self, rect, label: str):
        rx, ry, rw, rh = rect
        draw_rect(rx, ry, rw, rh, MergeConstants.BTN_COLOR.value)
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
            color=MergeConstants.BTN_TEXT_COLOR.value,
        )

    def _draw_carousel(self):
        """Draw the visible window of PDF first-page thumbnails and nav arrows."""
        files = self.file_manager.selected_files
        self.left_arrow_rect = None
        self.right_arrow_rect = None

        if not files:
            return

        visible_count = MergeConstants.VISIBLE_COUNT.value
        thumb_w = MergeConstants.THUMB_WIDTH.value
        thumb_h = MergeConstants.THUMB_HEIGHT.value
        gap = MergeConstants.THUMB_GAP.value
        thumb_y = ViewConstants.CARD_Y.value + MergeConstants.CAROUSEL_Y_OFFSET.value

        start = self.carousel_index
        visible_files = files[start : start + visible_count]

        row_width = len(visible_files) * thumb_w + max(0, len(visible_files) - 1) * gap
        start_x = ViewConstants.CARD_X.value + (ViewConstants.CARD_WIDTH.value - row_width) // 2

        for i, path in enumerate(visible_files):
            thumb_x = start_x + i * (thumb_w + gap)

            # Subtle border behind each thumbnail so white PDFs stand out on the white card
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

            # Label underneath thumbnail
            name = os.path.basename(path)
            if len(name) > 18:
                name = name[:15] + "..."
            caption = f"{start + i + 1}. {name}"
            cap_w, _ = _measure_text(caption, self.font)
            cap_x = thumb_x + (thumb_w - cap_w) // 2
            self.text_renderer.font = self.font
            self.text_renderer.draw_text_over_image(
                caption,
                cap_x,
                thumb_y + thumb_h + 10,
                ViewConstants.WINDOW_WIDTH.value,
                ViewConstants.WINDOW_HEIGHT.value,
                color=MergeConstants.TEXT_COLOR.value,
            )

        # Navigation arrows
        arrow_size = MergeConstants.ARROW_SIZE.value
        arrow_gap = MergeConstants.ARROW_GAP.value
        arrow_y = thumb_y + (thumb_h - arrow_size) // 2

        if self.carousel_index > 0:
            self.left_arrow_rect = (start_x - arrow_gap - arrow_size, arrow_y, arrow_size, arrow_size)
            self._draw_arrow_button(self.left_arrow_rect, "<")

        if self.carousel_index + visible_count < len(files):
            self.right_arrow_rect = (start_x + row_width + arrow_gap, arrow_y, arrow_size, arrow_size)
            self._draw_arrow_button(self.right_arrow_rect, ">")

    def draw(self):
        draw_rect(
            self.btn_x,
            self.btn_y,
            self.btn_w,
            self.btn_h,
            MergeConstants.BTN_COLOR.value,
        )

        label = MergeConstants.BTN_LABEL.value
        label_w, label_h = _measure_text(label, self.font)
        label_x = self.btn_x + (self.btn_w - label_w) // 2
        label_y = self.btn_y + (self.btn_h - label_h) // 2

        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            label,
            label_x,
            label_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=MergeConstants.BTN_TEXT_COLOR.value,
        )

        self._draw_carousel()

    def handle_click(self, x: float, y: float) -> str:
        if (self.btn_x <= x <= self.btn_x + self.btn_w and
                self.btn_y <= y <= self.btn_y + self.btn_h):
            self.file_manager.open_multiple_file_dialog(title="Select PDF files to merge")
            self._load_missing_thumbnails()
            return None

        max_index = max(0, len(self.file_manager.selected_files) - MergeConstants.VISIBLE_COUNT.value)
        if self._point_in_rect(x, y, self.left_arrow_rect):
            self.carousel_index = max(0, self.carousel_index - 1)
        elif self._point_in_rect(x, y, self.right_arrow_rect):
            self.carousel_index = min(max_index, self.carousel_index + 1)

        return None

    def handle_mouse_move(self, x: float, y: float):
        """Handle mouse movement."""
        pass

    def handle_scroll(self, yoffset: float):
        """Scroll the thumbnail carousel horizontally with the mouse wheel."""
        max_index = max(0, len(self.file_manager.selected_files) - MergeConstants.VISIBLE_COUNT.value)
        if yoffset > 0:
            self.carousel_index = max(0, self.carousel_index - 1)
        elif yoffset < 0:
            self.carousel_index = min(max_index, self.carousel_index + 1)

    def handle_key(self, key, scancode, action, mods, window=None):
        """Handle keyboard input."""
        pass
