from enum import Enum
from view_constants import ViewConstants
from PIL import ImageFont
from render_text import TextRenderer
import os
from helpers import draw_rect, _measure_text
from file_manager import FileManager

class MergeConstants(Enum):
    """Merge view configuration constants."""
    TITLE_Y_OFFSET = 40
    START_X_OFFSET = 60

    BTN_X_OFFSET = 60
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

    def get_data(self):
        return None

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

        list_x = self.btn_x
        list_y = ViewConstants.CARD_Y.value + MergeConstants.LIST_START_Y.value
        for i, path in enumerate(self.file_manager.selected_files):
            name = os.path.basename(path)
            self.text_renderer.draw_text_over_image(
                f"{i + 1}. {name}",
                list_x,
                list_y + (i * MergeConstants.LIST_LINE_HEIGHT.value),
                ViewConstants.WINDOW_WIDTH.value,
                ViewConstants.WINDOW_HEIGHT.value,
                color=MergeConstants.TEXT_COLOR.value,
            )

    def handle_click(self, x: float, y: float) -> str:
        if (self.btn_x <= x <= self.btn_x + self.btn_w and
                self.btn_y <= y <= self.btn_y + self.btn_h):
            self.file_manager.open_multiple_file_dialog(title="Select PDF files to merge")
        return None

    def handle_mouse_move(self, x: float, y: float):
        """Handle mouse movement."""
        pass

    def handle_scroll(self, yoffset: float):
        """Handle scroll events."""
        pass

    def handle_key(self, key, scancode, action, mods, window=None):
        """Handle keyboard input."""
        pass
