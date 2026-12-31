from enum import Enum
from view_constants import ViewConstants
from view_base_class import PdfViewBase, PdfViewConstants
from helpers import draw_rect, _measure_text
from pdf_manager import load_all_pdf_page_textures, draw_pdf_page


class ArrangeConstants(Enum):
    """Arrange view configuration constants."""
    TITLE_Y_OFFSET = 40
    START_X_OFFSET = 60
    SAVE_BTN_LABEL = "Save PDF"
    BTN_GAP = 16
    ORIGINAL_PAGE_NOTE = "Original page number in parenthesis"


class Arrange(PdfViewBase):
    """View for reordering pages in a PDF via drag-and-drop thumbnails."""

    def __init__(self, background=None):
        super().__init__(
            background=background,
            allow_multiple=False,
            btn_label="Select PDF",
            dialog_title="Select a PDF file to arrange",
        )
        self.page_order: list[int] = []        # Current display order (original 0-based indices)
        self.page_textures: list[tuple] = []   # Indexed by original page index
        self.loaded_pdf_path: str | None = None

        self.save_btn_x = self.btn_x + self.btn_w + ArrangeConstants.BTN_GAP.value
        self.save_btn_y = self.btn_y
        self.save_btn_w = self.btn_w
        self.save_btn_h = self.btn_h

    def on_files_selected(self):
        """Load every page thumbnail when a new PDF is selected."""
        if not self.file_manager.selected_files:
            return

        pdf_path = self.file_manager.selected_files[0]
        if pdf_path == self.loaded_pdf_path:
            return

        self.loaded_pdf_path = pdf_path
        self.page_textures = load_all_pdf_page_textures(
            pdf_path,
            zoom=PdfViewConstants.CAROUSEL_ZOOM.value,
        )
        self.page_order = list(range(len(self.page_textures)))
        self.scroll_offset = 0
        self.dragging_index = None

    def _get_scroll_metrics(self) -> tuple[float, float]:
        """Use the number of pages (not files) for scrolling."""
        if not self.page_order:
            return 0, 0

        cols = PdfViewConstants.GRID_COLUMNS.value
        rows = (len(self.page_order) + cols - 1) // cols
        content_height = (
            PdfViewConstants.GRID_START_Y_OFFSET.value
            + rows * (PdfViewConstants.THUMB_HEIGHT.value + PdfViewConstants.THUMB_GAP_Y.value)
        )
        max_scroll = max(0, content_height - ViewConstants.CARD_HEIGHT.value)
        return content_height, max_scroll

    def _get_thumbnail_index_at(self, x: float, y: float):
        """Return the grid slot index under (x, y), or None."""
        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value
        for i in range(len(self.page_order)):
            tx, ty = self._get_thumbnail_pos(i)
            if self._point_in_rect(x, y, (tx, ty, thumb_w, thumb_h)):
                return i
        return None

    def _draw_single_page_thumbnail(self, slot_idx: int, orig_page_idx: int, thumb_x: float, thumb_y: float):
        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value

        draw_rect(thumb_x - 2, thumb_y - 2, thumb_w + 4, thumb_h + 4, (0.85, 0.87, 0.90, 1.0))
        draw_rect(thumb_x, thumb_y, thumb_w, thumb_h, (1.0, 1.0, 1.0, 1.0))

        tex_id, img_w, img_h = self.page_textures[orig_page_idx]
        scale = min(thumb_w / img_w, thumb_h / img_h)
        draw_w = img_w * scale
        draw_h = img_h * scale
        draw_x = thumb_x + (thumb_w - draw_w) / 2
        draw_y = thumb_y + (thumb_h - draw_h) / 2
        draw_pdf_page(tex_id, img_w, img_h, draw_x, draw_y, thumb_w, thumb_h)

        # Show new slot position and original page number
        caption = f"Page {slot_idx + 1} (Page {orig_page_idx + 1})"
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
        if not self.page_order:
            return

        thumb_w = PdfViewConstants.THUMB_WIDTH.value
        thumb_h = PdfViewConstants.THUMB_HEIGHT.value
        hover_idx = (
            self._get_thumbnail_index_at(self.drag_mouse_x, self.drag_mouse_y)
            if self.dragging_index is not None
            else None
        )

        for i, orig_idx in enumerate(self.page_order):
            thumb_x, thumb_y = self._get_thumbnail_pos(i)

            if i == self.dragging_index:
                draw_rect(thumb_x - 2, thumb_y - 2, thumb_w + 4, thumb_h + 4, (0.90, 0.92, 0.95, 1.0))
                draw_rect(thumb_x, thumb_y, thumb_w, thumb_h, (0.96, 0.97, 0.98, 1.0))
                continue

            if hover_idx == i and hover_idx != self.dragging_index:
                draw_rect(thumb_x - 4, thumb_y - 4, thumb_w + 8, thumb_h + 8, PdfViewConstants.BTN_COLOR.value)

            self._draw_single_page_thumbnail(i, orig_idx, thumb_x, thumb_y)

        # Draw dragged page last so it floats on top
        if self.dragging_index is not None and 0 <= self.dragging_index < len(self.page_order):
            drag_x = self.drag_mouse_x - self.drag_offset_x
            drag_y = self.drag_mouse_y - self.drag_offset_y
            orig_idx = self.page_order[self.dragging_index]
            self._draw_single_page_thumbnail(self.dragging_index, orig_idx, drag_x, drag_y)

    def _draw_save_button(self):
        if len(self.page_order) < 2:
            return

        rect = (self.save_btn_x, self.save_btn_y, self.save_btn_w, self.save_btn_h)
        self._draw_3d_button(
            rect,
            ArrangeConstants.SAVE_BTN_LABEL.value,
            pressed=(self.pressed_btn == "save"),
        )

    def _draw_original_page_note(self):
        if not self.page_order:
            return

        cols = PdfViewConstants.GRID_COLUMNS.value
        last_col_x, _ = self._get_thumbnail_pos(cols - 1)
        grid_right = last_col_x + PdfViewConstants.THUMB_WIDTH.value

        note = ArrangeConstants.ORIGINAL_PAGE_NOTE.value
        note_w, note_h = _measure_text(note, self.font)
        note_x = grid_right - note_w
        note_y = self.save_btn_y + (self.save_btn_h - note_h) // 2

        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            note,
            note_x,
            note_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=PdfViewConstants.TEXT_COLOR.value,
        )

    def draw(self):
        super().draw()
        self._draw_save_button()
        self._draw_original_page_note()

    def handle_click(self, x: float, y: float) -> str:
        if len(self.page_order) >= 2:
            btn_rect = (self.save_btn_x, self.save_btn_y, self.save_btn_w, self.save_btn_h)
            if self._point_in_rect(x, y, btn_rect):
                self.pressed_btn = "save"
                return None

        return super().handle_click(x, y)

    def handle_mouse_release(self, x: float, y: float):
        if self.pressed_btn == "save":
            self.pressed_btn = None
            btn_rect = (self.save_btn_x, self.save_btn_y, self.save_btn_w, self.save_btn_h)
            if self._point_in_rect(x, y, btn_rect):
                self.file_manager.rearrange(self.page_order)
            return

        if self.pressed_btn == "select":
            self.pressed_btn = None
            self.handle_select_button_click(x, y)
            return

        if self.dragging_index is None:
            return

        target_idx = self._get_thumbnail_index_at(x, y)
        if target_idx is not None and target_idx != self.dragging_index:
            moved = self.page_order.pop(self.dragging_index)
            self.page_order.insert(target_idx, moved)

        self.dragging_index = None
