from enum import Enum
from PIL import ImageFont
from helpers import draw_texture, get_offsets, resource_path
from render_text import TextRenderer
from view_constants import ViewConstants
import gl_wrapper as gl


class EulaConstants(Enum):
    """EULA screen configuration constants."""

    # Layout positioning
    START_X_OFFSET = 60  # Offset from card left edge
    CONTENT_WIDTH = 600  # Max width for text content

    # Title
    TITLE_Y = 110
    TITLE_SIZE = 24
    TITLE_THICKNESS = 1
    TITLE_LETTER_SPACING = 1

    # Content
    CONTENT_START_Y = 160
    SECTION_SPACING = 25  # Space between sections
    LINE_HEIGHT = 18  # Space between lines within a section
    TEXT_SIZE = 11
    HEADING_SIZE = 12
    HEADING_LETTER_SPACING = 0
    CONTENT_LETTER_SPACING = 0

    # Back button
    BACK_BTN_X_OFFSET = 20
    BACK_BTN_Y_OFFSET = 20
    BACK_BTN_WIDTH = 80
    BACK_BTN_HEIGHT = 75
    BACK_BTN_ICON = "Assets/arrow_right.png"
    BACK_BTN_DEST = "WELCOME"

    # Colors
    TEXT_PRIMARY = (45, 55, 72, 255)    # Dark slate
    TEXT_TITLE = (78, 27, 16, 255)      # From text_assets_eula.txt (RGB 78, 27, 16)
    TEXT_HEADING = (78, 27, 16, 255)    # Matches title color
    TEXT_BODY = (60, 60, 60, 255)       # Dark grey for body text
    BUTTON_BG = (235/255, 220/255, 200/255, 1)

    # EULA text content (from text_assets_eula.txt)
    EULA_TITLE = "END USER LICENSE AGREEMENT"
    EULA_SECTIONS = (
        (
            "1. Agreement",
            (
                'This End User License Agreement ("Agreement") is a legal agreement between you ("User") and',
                'the Developer for the software product "Arrange" ("Software").',
                "By installing or using the Software, you agree to be bound by the terms of this Agreement.",
            ),
        ),
        (
            "2. Disclaimer of warranties",
            (
                'The software is provided "as is", without warranty of any kind, express',
                "or implied, including but not limited to the warranties of merchantability,",
                "fitness for a particular purpose and noninfringement. The entire risk as to",
                "the quality and performance of the software is with you.",
            ),
        ),
        (
            "3. Limitation of liability",
            (
                "In no event shall the Developer be liable for any special, incidental,",
                "indirect, or consequential damages whatsoever (including, without",
                "limitation, damages for loss of business profits, business interruption,",
                "loss of business or personal information, or any other pecuniary loss) arising out of",
                "the use of or inability to use this software.",
            ),
        ),
    )


class Eula:
    """EULA screen showing the End User License Agreement."""

    def __init__(self, income=None, expenses=None, planned_expenses=None, background=None):
        """Initialize the EULA screen.

        Parameters
        ----------
        background : Background
            The shared Background instance for text cutout effects.
        """
        self.background = background
        self.get_offsets = get_offsets

        # Back button
        self.back_btn_texture = gl.load_texture(resource_path(EulaConstants.BACK_BTN_ICON.value), transpose=True)
        self.back_btn_x = ViewConstants.SIDEBAR_WIDTH.value + EulaConstants.BACK_BTN_X_OFFSET.value
        self.back_btn_y = EulaConstants.BACK_BTN_Y_OFFSET.value

        # Text renderer and fonts
        self.text_renderer = TextRenderer()
        self.title_font = ImageFont.truetype(ViewConstants.FONT_TYPE.value, EulaConstants.TITLE_SIZE.value)
        self.heading_font = ImageFont.truetype(ViewConstants.FONT_TYPE.value, EulaConstants.HEADING_SIZE.value)
        self.body_font = ImageFont.truetype(ViewConstants.FONT_TYPE.value, EulaConstants.TEXT_SIZE.value)

    def get_data(self):
        return None

    def _draw_text(self, text: str, x: float, y: float, font, color: tuple):
        self.text_renderer.font = font
        self.text_renderer.draw_text_over_image(
            text,
            x,
            y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=color,
        )

    def draw_eula_content(self):
        """Draw the EULA title, headings, and body text."""
        x = ViewConstants.CARD_X.value + EulaConstants.START_X_OFFSET.value

        # Title with bold offset effect (matches thickness: 1 in text_assets_eula.txt)
        title_y = ViewConstants.CARD_Y.value + EulaConstants.TITLE_Y.value
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            self._draw_text(
                EulaConstants.EULA_TITLE.value,
                x + dx,
                title_y + dy,
                self.title_font,
                EulaConstants.TEXT_TITLE.value,
            )

        # Sections
        y = ViewConstants.CARD_Y.value + EulaConstants.CONTENT_START_Y.value
        for heading, lines in EulaConstants.EULA_SECTIONS.value:
            self._draw_text(heading, x, y, self.heading_font, EulaConstants.TEXT_HEADING.value)
            y += EulaConstants.LINE_HEIGHT.value + 4

            for line in lines:
                self._draw_text(line, x, y, self.body_font, EulaConstants.TEXT_BODY.value)
                y += EulaConstants.LINE_HEIGHT.value

            y += EulaConstants.SECTION_SPACING.value

    def draw_back_button(self):
        """Draw the back button."""
        draw_texture(
            self.back_btn_texture[0],
            self.back_btn_x,
            self.back_btn_y,
            EulaConstants.BACK_BTN_WIDTH.value,
            EulaConstants.BACK_BTN_HEIGHT.value
        )

    def draw(self):
        """Draw the EULA screen."""
        self.draw_back_button()
        self.draw_eula_content()

    def handle_click(self, x: float, y: float) -> str:
        """Handle mouse clicks.

        Parameters
        ----------
        x : float
            Mouse X position.
        y : float
            Mouse Y position.

        Returns
        -------
        str
            View name to switch to, or None.
        """
        # Check back button click
        if (self.back_btn_x <= x <= self.back_btn_x + EulaConstants.BACK_BTN_WIDTH.value and
            self.back_btn_y <= y <= self.back_btn_y + EulaConstants.BACK_BTN_HEIGHT.value):
            return EulaConstants.BACK_BTN_DEST.value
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
