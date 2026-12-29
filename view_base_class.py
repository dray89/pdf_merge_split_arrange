import os
from enum import Enum
from PIL import ImageFont
from view_constants import ViewConstants
from render_text import TextRenderer
from file_manager import FileManager
from helpers import draw_rect, draw_bg_cutout_rect, draw_3d_bg_cutout_button, _measure_text
from pdf_manager import load_pdf_page_texture, draw_pdf_page
from scrollbar import ScrollBar

class PdfViewConstants(Enum):
    """Shared constants for PDF manipulation views."""
    BTN_X_OFFSET = 61
    BTN_Y_OFFSET = 100
    BTN_WIDTH = 160
    BTN_HEIGHT = 38
    BTN_3D_DEPTH = 4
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


        self.pressed_btn = None
        self.dragging_index = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.drag_mouse_x = 0
        self.drag_mouse_y = 0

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

    def _draw_3d_button(self, rect, label: str, pressed: bool = False):
        rx, ry, rw, rh = rect
        depth = PdfViewConstants.BTN_3D_DEPTH.value
        press_offset = (depth - 1) if pressed else 0

        draw_3d_bg_cutout_button(
            self.background, rx, ry, rw, rh, depth=depth, pressed=pressed
        )

        label_w, label_h = _measure_text(label, self.font)
        label_x = rx + (rw - label_w) // 2 + press_offset
        label_y = ry + (rh - label_h) // 2 + press_offset

        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            label,
            label_x,
            label_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=PdfViewConstants.BTN_TEXT_COLOR.value,
        )

    def _draw_select_button(self):
        rect = (self.btn_x, self.btn_y, self.btn_w, self.btn_h)
        self._draw_3d_button(rect, self.btn_label, pressed=(self.pressed_btn == "select"))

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

    def _draw_single_thumbnail(self, i: int, path: str, thumb_x: float, thumb_y: float):
        """Draw one PDF thumbnail card, its first-page texture, and its caption."""
        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value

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

    def _draw_carousel(self):
        files = self.file_manager.selected_files
        if not files:
            return

        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value
        hover_idx = (
            self._get_thumbnail_index_at(self.drag_mouse_x, self.drag_mouse_y)
            if self.dragging_index is not None
            else None
        )

        for i, path in enumerate(files):
            thumb_x, thumb_y = self._get_thumbnail_pos(i)

            if i == self.dragging_index:
                # Leave a light placeholder behind while dragging
                draw_rect(thumb_x - 2, thumb_y - 2, thumb_w + 4, thumb_h + 4, (0.90, 0.92, 0.95, 1.0))
                draw_rect(thumb_x, thumb_y, thumb_w, thumb_h, (0.96, 0.97, 0.98, 1.0))
                continue

            if hover_idx == i and hover_idx != self.dragging_index:
                draw_rect(thumb_x - 4, thumb_y - 4, thumb_w + 8, thumb_h + 8, PdfViewConstants.BTN_COLOR.value)

            self._draw_single_thumbnail(i, path, thumb_x, thumb_y)

        # Draw the dragged thumbnail last so it floats on top
        if self.dragging_index is not None and 0 <= self.dragging_index < len(files):
            drag_x = self.drag_mouse_x - self.drag_offset_x
            drag_y = self.drag_mouse_y - self.drag_offset_y
            self._draw_single_thumbnail(self.dragging_index, files[self.dragging_index], drag_x, drag_y)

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
        btn_rect = (self.btn_x, self.btn_y, self.btn_w, self.btn_h)
        if self._point_in_rect(x, y, btn_rect):
            self.pressed_btn = "select"
            return None

        hit_idx = self._get_thumbnail_index_at(x, y)
        if hit_idx is not None:
            tx, ty = self._get_thumbnail_pos(hit_idx)
            self.dragging_index = hit_idx
            self.drag_offset_x = x - tx
            self.drag_offset_y = y - ty
            self.drag_mouse_x = x
            self.drag_mouse_y = y
        return None

    def handle_mouse_move(self, x: float, y: float):
        if self.dragging_index is not None:
            self.drag_mouse_x = x
            self.drag_mouse_y = y

    def handle_mouse_release(self, x: float, y: float):
        was_pressed = self.pressed_btn
        self.pressed_btn = None

        if was_pressed == "select":
            self.handle_select_button_click(x, y)
            return

        if self.dragging_index is None:
            return

        target_idx = self._get_thumbnail_index_at(x, y)
        if target_idx is not None and target_idx != self.dragging_index:
            files = self.file_manager.selected_files
            moved = files.pop(self.dragging_index)
            files.insert(target_idx, moved)

        self.dragging_index = None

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


    def _get_thumbnail_index_at(self, x: float, y: float):
        """Return the index of the thumbnail under (x, y), or None."""
        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value
        for i in range(len(self.file_manager.selected_files)):
            tx, ty = self._get_thumbnail_pos(i)
            if self._point_in_rect(x, y, (tx, ty, thumb_w, thumb_h)):
                return i
        return None