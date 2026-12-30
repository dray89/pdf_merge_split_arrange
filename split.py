from enum import Enum
import pymupdf
from view_constants import ViewConstants, AppConstants
from view_base_class import PdfViewBase, PdfViewConstants
from helpers import draw_rect, draw_3d_bg_cutout_button, _measure_text
from pdf_manager import load_pdf_page_texture, draw_pdf_page


class SplitConstants(Enum):
    """Split view configuration constants."""
    BTN_LABEL = "Split PDF"
    BTN_GAP = 16

    # Framed PDF viewer (left column)
    VIEWER_X_OFFSET = 61
    VIEWER_Y_OFFSET = 162
    VIEWER_W = 360
    VIEWER_H = 460
    FRAME_THICKNESS = 14
    VIEWER_ZOOM = 1.2

    # Page navigation row under viewer
    NAV_GAP_Y = 12
    NAV_BTN_W = 78
    NAV_BTN_H = 32

    # Right column (selected chips above dropdown)
    PANEL_X_OFFSET = 456
    PANEL_W = 306
    CHIPS_Y_OFFSET = 162
    CHIP_H = 30
    CHIP_GAP = 8
    CHIP_PAD_X = 10
    CHIP_CLOSE_SIZE = 16

    # Dropdown
    DROPDOWN_H = 36
    DROPDOWN_ROW_H = 30
    DROPDOWN_VISIBLE_ROWS = 8


class Split(PdfViewBase):
    """View for splitting a PDF file using a framed viewer and multi-select dropdown."""

    def __init__(self, background=None):
        super().__init__(
            background=background,
            allow_multiple=False,
            btn_label="Select PDF",
            dialog_title="Select a PDF file to split",
        )
        self.split_btn_x = self.btn_x + self.btn_w + SplitConstants.BTN_GAP.value
        self.split_btn_y = self.btn_y
        self.split_btn_w = self.btn_w
        self.split_btn_h = self.btn_h

        self.total_pages = 0
        self.current_page = 0       # 0-based index displayed in the framed viewer
        self.page_texture = None    # (tex_id, img_w, img_h) for current_page only

        self.page_numbers_to_split = []  # Sorted 1-based "split after page N" markers
        self.dropdown_open = False
        self.dropdown_scroll = 0
        self.dragging_dropdown_scrollbar = False
        self.dropdown_drag_offset_y = 0
        self.hover_page = None

    def split_pdf(self):
        return self.file_manager.split(self.page_numbers_to_split)

    def _split_button_visible(self) -> bool:
        return bool(self.file_manager.selected_files)

    def _split_btn_rect(self):
        return (self.split_btn_x, self.split_btn_y, self.split_btn_w, self.split_btn_h)

    def _viewer_rect(self):
        return (
            ViewConstants.CARD_X.value + SplitConstants.VIEWER_X_OFFSET.value,
            ViewConstants.CARD_Y.value + SplitConstants.VIEWER_Y_OFFSET.value,
            SplitConstants.VIEWER_W.value,
            SplitConstants.VIEWER_H.value,
        )

    def _nav_rects(self):
        vx, vy, vw, vh = self._viewer_rect()
        nav_y = vy + vh + SplitConstants.NAV_GAP_Y.value
        bw = SplitConstants.NAV_BTN_W.value
        bh = SplitConstants.NAV_BTN_H.value
        prev_rect = (vx, nav_y, bw, bh)
        next_rect = (vx + vw - bw, nav_y, bw, bh)
        return prev_rect, next_rect, nav_y, bh

    def _get_chip_rects(self):
        """Return list of (page_num, chip_rect, close_rect) in wrapping rows."""
        px = ViewConstants.CARD_X.value + SplitConstants.PANEL_X_OFFSET.value
        py = ViewConstants.CARD_Y.value + SplitConstants.CHIPS_Y_OFFSET.value + 24
        max_x = px + SplitConstants.PANEL_W.value
        chip_h = SplitConstants.CHIP_H.value
        gap = SplitConstants.CHIP_GAP.value
        pad = SplitConstants.CHIP_PAD_X.value
        close_s = SplitConstants.CHIP_CLOSE_SIZE.value

        cx, cy = px, py
        items = []
        for p in self.page_numbers_to_split:
            label = f"{p} | {p + 1}"
            tw, _ = _measure_text(label, self.font)
            cw = pad + tw + 8 + close_s + 6
            if cx + cw > max_x and cx > px:
                cx = px
                cy += chip_h + gap
            chip_rect = (cx, cy, cw, chip_h)
            close_rect = (cx + cw - close_s - 5, cy + (chip_h - close_s) // 2, close_s, close_s)
            items.append((p, chip_rect, close_rect))
            cx += cw + gap
        return items

    def _dropdown_header_rect(self):
        px = ViewConstants.CARD_X.value + SplitConstants.PANEL_X_OFFSET.value
        chips = self._get_chip_rects()
        if chips:
            last_y = chips[-1][1][1] + SplitConstants.CHIP_H.value + 16
        else:
            last_y = ViewConstants.CARD_Y.value + SplitConstants.CHIPS_Y_OFFSET.value + 60
        return (px, last_y, SplitConstants.PANEL_W.value, SplitConstants.DROPDOWN_H.value)

    def _dropdown_max_scroll(self) -> int:
        return max(0, (self.total_pages - 1) - SplitConstants.DROPDOWN_VISIBLE_ROWS.value)

    def _dropdown_scrollbar_rects(self):
        """Return (track_rect, thumb_rect) for the dropdown scrollbar, or (None, None)."""
        if not self.dropdown_open or self.total_pages <= 1:
            return None, None
        max_scroll = self._dropdown_max_scroll()
        if max_scroll <= 0:
            return None, None

        dx, dy, dw, dh = self._dropdown_header_rect()
        vis = SplitConstants.DROPDOWN_VISIBLE_ROWS.value
        total_items = self.total_pages - 1
        list_y = dy + dh + 4
        list_h = vis * SplitConstants.DROPDOWN_ROW_H.value
        sb_w = AppConstants.SCROLLBAR_WIDTH.value
        track_rect = (dx + dw - sb_w, list_y, sb_w, list_h)

        visible_ratio = min(1.0, vis / total_items)
        thumb_h = max(AppConstants.SCROLLBAR_MIN_THUMB_HEIGHT.value, list_h * visible_ratio)
        scroll_ratio = self.dropdown_scroll / max_scroll
        thumb_y = list_y + (list_h - thumb_h) * scroll_ratio
        thumb_rect = (dx + dw - sb_w, thumb_y, sb_w, thumb_h)
        return track_rect, thumb_rect

    def _set_dropdown_scroll_from_thumb_y(self, thumb_y: float):
        track_rect, thumb_rect = self._dropdown_scrollbar_rects()
        if track_rect is None:
            return
        max_scroll = self._dropdown_max_scroll()
        usable_h = track_rect[3] - thumb_rect[3]
        if usable_h <= 0:
            return
        ratio = max(0.0, min(1.0, (thumb_y - track_rect[1]) / usable_h))
        self.dropdown_scroll = int(round(ratio * max_scroll))

    def _get_dropdown_row_rects(self):
        """Return list of (page_num, row_rect) for the currently visible dropdown slice."""
        if not self.dropdown_open or self.total_pages <= 1:
            return []

        dx, dy, dw, dh = self._dropdown_header_rect()
        row_h = SplitConstants.DROPDOWN_ROW_H.value
        vis = SplitConstants.DROPDOWN_VISIBLE_ROWS.value
        max_page = self.total_pages - 1
        start_idx = max(0, min(self._dropdown_max_scroll(), int(self.dropdown_scroll)))
        pages = range(start_idx + 1, min(max_page, start_idx + vis) + 1)

        row_w = dw - AppConstants.SCROLLBAR_WIDTH.value if self._dropdown_max_scroll() > 0 else dw
        list_y = dy + dh + 4
        return [(p, (dx, list_y + i * row_h, row_w, row_h)) for i, p in enumerate(pages)]

    def on_files_selected(self):
        if not self.file_manager.selected_files:
            return
        path = self.file_manager.selected_files[0]
        with pymupdf.open(path) as doc:
            self.total_pages = len(doc)
        self.page_numbers_to_split = []
        self.dropdown_open = False
        self.dropdown_scroll = 0
        self.dragging_dropdown_scrollbar = False
        self.hover_page = None
        self._set_viewer_page(0)

    def _set_viewer_page(self, page_index: int):
        if not self.file_manager.selected_files or self.total_pages == 0:
            return
        page_index = max(0, min(self.total_pages - 1, page_index))
        self.current_page = page_index
        self.page_texture = load_pdf_page_texture(
            self.file_manager.selected_files[0],
            page_index=page_index,
            zoom=SplitConstants.VIEWER_ZOOM.value,
        )

    def _toggle_split_page(self, page_num: int):
        if page_num in self.page_numbers_to_split:
            self.page_numbers_to_split.remove(page_num)
        else:
            self.page_numbers_to_split.append(page_num)
            self.page_numbers_to_split.sort()
        self._set_viewer_page(page_num - 1)

    def _draw_split_button(self):
        if not self._split_button_visible():
            return
        self._draw_3d_button(
            self._split_btn_rect(),
            SplitConstants.BTN_LABEL.value,
            pressed=(self.pressed_btn == "split"),
        )

    def _draw_viewer(self):
        vx, vy, vw, vh = self._viewer_rect()
        t = SplitConstants.FRAME_THICKNESS.value

        # Outer drop shadow (opaque soft gray since GL_BLEND is off after draw_texture)
        draw_rect(vx + 6, vy + 8, vw, vh, (0.82, 0.85, 0.88, 1.0))
        # Thick 3D outer frame (light top/left bevel, dark bottom/right bevel)
        draw_rect(vx, vy, vw, vh, (0.38, 0.44, 0.52, 1.0))
        draw_rect(vx, vy, vw, 4, (0.72, 0.77, 0.84, 1.0))
        draw_rect(vx, vy, 4, vh, (0.72, 0.77, 0.84, 1.0))
        draw_rect(vx, vy + vh - 4, vw, 4, (0.20, 0.24, 0.30, 1.0))
        draw_rect(vx + vw - 4, vy, 4, vh, (0.20, 0.24, 0.30, 1.0))

        # Inner recessed bezel + white paper backing
        ix, iy, iw, ih = vx + t, vy + t, vw - t * 2, vh - t * 2
        draw_rect(ix - 2, iy - 2, iw + 4, ih + 4, (0.15, 0.19, 0.24, 1.0))
        draw_rect(ix, iy, iw, ih, (1.0, 1.0, 1.0, 1.0))

        if self.page_texture is not None:
            tex_id, img_w, img_h = self.page_texture
            pad = 8
            scale = min((iw - pad) / img_w, (ih - pad) / img_h)
            draw_w = img_w * scale
            draw_h = img_h * scale
            draw_pdf_page(
                tex_id, img_w, img_h,
                ix + (iw - draw_w) / 2,
                iy + (ih - draw_h) / 2,
                iw - pad, ih - pad,
            )

        # Page navigation controls under the viewer
        prev_rect, next_rect, nav_y, nav_h = self._nav_rects()
        self._draw_3d_button(prev_rect, "< Prev", pressed=(self.pressed_btn == "prev"))
        self._draw_3d_button(next_rect, "Next >", pressed=(self.pressed_btn == "next"))

        indicator = f"Page {self.current_page + 1} / {self.total_pages}"
        ind_w, ind_h = _measure_text(indicator, self.font)
        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            indicator,
            vx + (vw - ind_w) // 2,
            nav_y + (nav_h - ind_h) // 2,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=PdfViewConstants.TEXT_COLOR.value,
        )

    def _draw_chips(self):
        px = ViewConstants.CARD_X.value + SplitConstants.PANEL_X_OFFSET.value
        header_y = ViewConstants.CARD_Y.value + SplitConstants.CHIPS_Y_OFFSET.value
        w_win = ViewConstants.WINDOW_WIDTH.value
        h_win = ViewConstants.WINDOW_HEIGHT.value

        self.text_renderer.font = self.font
        self.text_renderer.draw_text_over_image(
            "Selected split points:",
            px, header_y, w_win, h_win,
            color=PdfViewConstants.TEXT_COLOR.value,
        )

        chips = self._get_chip_rects()
        if not chips:
            self.text_renderer.draw_text_over_image(
                "None selected yet",
                px, header_y + 26, w_win, h_win,
                color=(120, 130, 145, 255),
            )
            return

        for p, (cx, cy, cw, ch), (xx, xy, xs, _) in chips:
            draw_3d_bg_cutout_button(self.background, cx, cy, cw, ch, depth=3, pressed=False)
            self.text_renderer.draw_text_over_image(
                f"{p} | {p + 1}",
                cx + SplitConstants.CHIP_PAD_X.value,
                cy + 7,
                w_win, h_win,
                color=PdfViewConstants.BTN_TEXT_COLOR.value,
            )
            # Clickable corner 'x' directly on the 3D chip (no dark backing square)
            self.text_renderer.draw_text_over_image(
                "x", xx + 4, xy - 1, w_win, h_win,
                color=(255, 255, 255, 255),
            )

    def _draw_dropdown(self):
        dx, dy, dw, dh = self._dropdown_header_rect()
        arrow = "^" if self.dropdown_open else "v"
        self._draw_3d_button(
            (dx, dy, dw, dh),
            f"Split between pages...  {arrow}",
            pressed=self.dropdown_open,
        )

        rows = self._get_dropdown_row_rects()
        if not rows:
            return

        list_x, list_y = rows[0][1][0], rows[0][1][1]
        list_w = dw
        list_h = len(rows) * SplitConstants.DROPDOWN_ROW_H.value

        # Panel shadow & container (opaque soft gray since GL_BLEND is off after draw_texture)
        draw_rect(list_x + 3, list_y + 4, list_w, list_h, (0.84, 0.87, 0.90, 1.0))
        draw_rect(list_x, list_y, list_w, list_h, (0.98, 0.99, 1.0, 1.0))
        draw_rect(list_x, list_y, list_w, 1, (0.78, 0.82, 0.88, 1.0))

        self.text_renderer.font = self.font
        w_win = ViewConstants.WINDOW_WIDTH.value
        h_win = ViewConstants.WINDOW_HEIGHT.value

        for p, (rx, ry, rw, rh) in rows:
            is_selected = p in self.page_numbers_to_split
            if is_selected:
                draw_rect(rx + 1, ry, rw - 2, rh, (0.85, 0.92, 0.99, 1.0))
            elif self.hover_page == p:
                draw_rect(rx + 1, ry, rw - 2, rh, (0.93, 0.95, 0.98, 1.0))

            mark = "[x] " if is_selected else "[ ] "
            self.text_renderer.draw_text_over_image(
                f"{mark}Between {p} & {p + 1}",
                rx + 12, ry + 7, w_win, h_win,
                color=PdfViewConstants.TEXT_COLOR.value,
            )

        track_rect, thumb_rect = self._dropdown_scrollbar_rects()
        if track_rect is not None:
            draw_rect(*track_rect, AppConstants.SCROLLBAR_TRACK_COLOR.value)
            draw_rect(*thumb_rect, AppConstants.SCROLLBAR_THUMB_COLOR.value)

    def draw(self):
        self._draw_select_button()
        self._draw_split_button()
        if self.file_manager.selected_files:
            self._draw_viewer()
            self._draw_chips()
            self._draw_dropdown()

    def handle_click(self, x: float, y: float) -> str:
        if self._split_button_visible() and self._point_in_rect(x, y, self._split_btn_rect()):
            self.pressed_btn = "split"
            return None

        if self.file_manager.selected_files:
            # 1. Chip corner 'x' removes; chip body previews that page
            for p, chip_rect, close_rect in self._get_chip_rects():
                if self._point_in_rect(x, y, close_rect):
                    self.page_numbers_to_split.remove(p)
                    return None
                if self._point_in_rect(x, y, chip_rect):
                    self._set_viewer_page(p - 1)
                    return None

            # 2. Dropdown header toggles open/closed
            if self._point_in_rect(x, y, self._dropdown_header_rect()):
                self.dropdown_open = not self.dropdown_open
                return None

            # 3. Dropdown scrollbar (thumb drag or track jump)
            track_rect, thumb_rect = self._dropdown_scrollbar_rects()
            if track_rect is not None and self._point_in_rect(x, y, track_rect):
                if self._point_in_rect(x, y, thumb_rect):
                    self.dragging_dropdown_scrollbar = True
                    self.dropdown_drag_offset_y = y - thumb_rect[1]
                else:
                    target_thumb_y = y - thumb_rect[3] / 2
                    self._set_dropdown_scroll_from_thumb_y(target_thumb_y)
                return None

            # 4. Dropdown rows toggle page selection and preview it
            for p, row_rect in self._get_dropdown_row_rects():
                if self._point_in_rect(x, y, row_rect):
                    self._toggle_split_page(p)
                    return None

            # 5. Prev / Next viewer buttons
            prev_rect, next_rect, _, _ = self._nav_rects()
            if self._point_in_rect(x, y, prev_rect):
                self.pressed_btn = "prev"
                return None
            if self._point_in_rect(x, y, next_rect):
                self.pressed_btn = "next"
                return None

            # Close dropdown when clicking outside it
            if self.dropdown_open:
                self.dropdown_open = False

        return super().handle_click(x, y)

    def handle_mouse_move(self, x: float, y: float):
        if self.dragging_dropdown_scrollbar:
            self._set_dropdown_scroll_from_thumb_y(y - self.dropdown_drag_offset_y)
            return

        self.hover_page = None
        for p, row_rect in self._get_dropdown_row_rects():
            if self._point_in_rect(x, y, row_rect):
                self.hover_page = p
                break
        super().handle_mouse_move(x, y)

    def handle_mouse_release(self, x: float, y: float):
        if self.dragging_dropdown_scrollbar:
            self.dragging_dropdown_scrollbar = False
            return

        if self.pressed_btn == "split":
            self.pressed_btn = None
            if self._point_in_rect(x, y, self._split_btn_rect()):
                self.split_pdf()
            return

        if self.pressed_btn == "prev":
            self.pressed_btn = None
            prev_rect, _, _, _ = self._nav_rects()
            if self._point_in_rect(x, y, prev_rect):
                self._set_viewer_page(self.current_page - 1)
            return

        if self.pressed_btn == "next":
            self.pressed_btn = None
            _, next_rect, _, _ = self._nav_rects()
            if self._point_in_rect(x, y, next_rect):
                self._set_viewer_page(self.current_page + 1)
            return

        super().handle_mouse_release(x, y)

    def handle_scroll(self, yoffset: float):
        if self.dropdown_open and self.total_pages > 1:
            max_scroll = self._dropdown_max_scroll()
            self.dropdown_scroll = max(0.0, min(float(max_scroll), self.dropdown_scroll - yoffset))
            return True
        super().handle_scroll(yoffset)
        return False
