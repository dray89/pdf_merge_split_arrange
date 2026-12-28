from enum import Enum
from view_constants import ViewConstants
from view_base_class import PdfViewBase

class ArrangeConstants(Enum):
    """Arrange view configuration constants."""
    TITLE_Y_OFFSET = 40
    START_X_OFFSET = 60


class Arrange(PdfViewBase):
    """View for reordering, rotating, or removing pages in a PDF."""

    def __init__(self, background=None):
        super().__init__(
            background=background,
            allow_multiple=False,
            btn_label="Select PDF",
            dialog_title="Select a PDF file to arrange",
        )

    '''
        def get_data(self):
            return None

        def draw(self):
            """Draw the Arrange view."""
            pass

        def handle_click(self, x: float, y: float) -> str:
            """Handle mouse clicks. Return a view name to switch to, or None."""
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
    '''