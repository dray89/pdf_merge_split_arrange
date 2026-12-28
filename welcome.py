from enum import Enum
from render_text import TextRenderer
from helpers import draw_rect, draw_texture, draw_textured_rect, calculate_text_width, resource_path
from helpers import get_offsets
from view_constants import ViewConstants
import math
import time
import gl_wrapper as gl
from icon import IconConstants
from pathlib import Path
from PIL import ImageFont

from helpers import _measure_text

class WelcomeConstants(Enum):
    """Welcome screen configuration constants with modern premium design."""

    # Text colors
    TEXT_TITLE = (45, 55, 72, 255)  # Dark slate for title #2d3748
    TEXT_SUBTITLE = (113, 128, 150, 255)  # Gray for subtitle #718096
    TEXT_BODY = (74, 85, 104, 255)  # Medium gray for body #4a5568
    TEXT_ACCENT = (21, 101, 192, 255)  # Blue accent color
    TEXT_LINK = (21, 101, 192, 255)  # Blue link color
    TITLE_FONT_SIZE = 20
    SUBTITLE_FONT_SIZE = 16
    EULA_FONT_SIZE = 11

    # Feature card colors
    FEATURE_CARD_BG = (1, 1, 1, 1) 
    FEATURE_CARD_BORDER = (1, 1, 1, 1) 
    FEATURE_CARD_HOVER_BORDER = (21/255, 101/255, 192/255, 1)  # Blue border on hover
    FEATURE_TITLE_IMG_SCALE = 1.2

    # Hero section
    HERO_ICON_SIZE = 180  # Icon size
    HERO_ICON_Y_OFFSET = 40  # From top of card (moved up from 60)
    TITLE_Y_OFFSET = 250  # Title position from card top
    SUBTITLE_Y_OFFSET = 290  # Subtitle position from card top

    # Feature cards grid
    FEATURES_START_Y = 340  # Where feature grid starts
    FEATURE_CARD_WIDTH = 180
    FEATURE_CARD_HEIGHT = 100
    FEATURE_CARD_GAP = 20
    FEATURE_CARD_RADIUS = 12
    FEATURE_TEXT_Y_OFFSET = 25  # Vertical distance between feature icon and feature text

    # Spacing
    LINE_HEIGHT = 20  # Space between lines
    LETTER_SPACING = 1  # Extra space between letters for title and feature cards
    SUBTITLE_LETTER_SPACING = 1  # Letter spacing for subtitle text
    THICKNESS = 1  # Text thickness for cutout effect

    # Content
    SUBTITLE_SCALE = 1.3
    EULA_Y_OFFSET = 650  # Position near bottom of card
    EULA_IMG_SCALE = 2  # Smaller text size

    FEATURE_ICON_SCALE = 5
    # Feature cards data (emoji, title, description)

    # Text image assets
    TITLE_TEXT = "Arrange"
    SUBTITLE_TEXT = "Merge, Split, Arrange PDF Files"
    EULA_TEXT = "By using Arrange, you agree to the EULA."
   
    # Pillar cutouts
    PILLAR_WIDTH = 50       # Width of the main vertical shaft
    PILLAR_MARGIN_X = 40    # Distance from the left/right edge of the white card
    PILLAR_MARGIN_Y = 50    # Distance from the top/bottom edge of the white card
    PILLAR_CAP_EXTRA = 16   # How much wider the top cap and bottom base are (8px per side)
    PILLAR_CAP_HEIGHT = 14  # Thickness of the top cap and bottom base

class FeatureImageConstants(Enum):
    FEATURE_PDF_IMAGE = 'Assets/pdf_icon.png'


class GettingStarted:
    """The first page people see when they open the app."""

    def __init__(self, background=None):
        """Set up the welcome screen with modern premium design.

        Args:
            background: The shared Background instance for text cutout effects
        """
        # Create our word-drawing helper
        self.text_renderer = TextRenderer()

        font_name = ViewConstants.FONT_TYPE.value
        self.title_font = ImageFont.truetype(font_name, WelcomeConstants.TITLE_FONT_SIZE.value)
        self.subtitle_font = ImageFont.truetype(font_name, WelcomeConstants.SUBTITLE_FONT_SIZE.value)
        self.eula_font = ImageFont.truetype(font_name, WelcomeConstants.EULA_FONT_SIZE.value)
        
        self.scroll_offset = 0  # No scrolling on welcome screen
        # Store background reference for text cutouts
        self.background = background

        # Track animation time for floating effect
        self.start_time = time.time()

        self.icon_textures = {}
        self.text_textures = {}
        self.load_resources()



    def _draw_bg_cutout_rect(self, x: float, y: float, w: float, h: float):
        """Draw a rectangle showing the exact matching slice of the background image."""
        if self.background is None:
            return

        # The full background texture spans from SIDEBAR_WIDTH to the right edge of the window
        bg_x = ViewConstants.SIDEBAR_WIDTH.value
        bg_w = ViewConstants.BG_WIDTH.value
        bg_h = ViewConstants.WINDOW_HEIGHT.value

        # Convert screen pixels (x, y, w, h) to texture coordinates (0.0 to 1.0).
        # V is flipped (1.0 - ...) to match draw_texture() in helpers.py.
        u0 = (x - bg_x) / bg_w
        u1 = (x + w - bg_x) / bg_w
        v_top = 1.0 - (y / bg_h)
        v_bottom = 1.0 - ((y + h) / bg_h)

        gl.color_4f(1, 1, 1, 1)
        gl.enable(gl.GLConstants.TEXTURE_2D)
        gl.enable(gl.GLConstants.BLEND)
        gl.blend(sfactor=gl.GLConstants.SRC_ALPHA, dfactor=gl.GLConstants.ONE_MINUS_SRC_ALPHA)
        gl.bind_texture(gl.GLConstants.TEXTURE_2D, self.background.texture_id)

        draw_textured_rect(x, y, w, h, ((u0, v_top), (u1, v_top), (u1, v_bottom), (u0, v_bottom)))

        gl.disable(gl.GLConstants.BLEND)
        gl.disable(gl.GLConstants.TEXTURE_2D)



    def _draw_pillar(self, x: float, y: float, shaft_w: float, total_h: float):
        """Draw a pillar cutout made of a top cap, vertical shaft, and bottom base."""
        cap_extra = WelcomeConstants.PILLAR_CAP_EXTRA.value
        cap_h = WelcomeConstants.PILLAR_CAP_HEIGHT.value
        cap_x = x - (cap_extra // 2)
        cap_w = shaft_w + cap_extra

        # Top cap
        self._draw_bg_cutout_rect(cap_x, y, cap_w, cap_h)
        # Main vertical shaft
        self._draw_bg_cutout_rect(x, y + cap_h, shaft_w, total_h - (cap_h * 2))
        # Bottom base
        self._draw_bg_cutout_rect(cap_x, y + total_h - cap_h, cap_w, cap_h)


    def draw_pillars(self):
        """Draw matching left and right pillar cutouts inside the white card."""
        card_x = ViewConstants.CARD_X.value
        card_y = ViewConstants.CARD_Y.value
        card_w = ViewConstants.CARD_WIDTH.value
        card_h = ViewConstants.CARD_HEIGHT.value

        pillar_w = WelcomeConstants.PILLAR_WIDTH.value
        margin_x = WelcomeConstants.PILLAR_MARGIN_X.value
        margin_y = WelcomeConstants.PILLAR_MARGIN_Y.value
        pillar_h = card_h - (margin_y * 2)

        left_x = card_x + margin_x
        right_x = card_x + card_w - margin_x - pillar_w
        top_y = card_y + margin_y

        self._draw_pillar(left_x, top_y, pillar_w, pillar_h)
        self._draw_pillar(right_x, top_y, pillar_w, pillar_h)


    def load_resources(self):
        self.hero_icon = gl.load_texture(resource_path(IconConstants.ICON_PATH.value), transpose = True)

        for const in FeatureImageConstants:
            self.icon_textures[const.name] = gl.load_texture(resource_path(const.value), transpose = True)


    def get_data(self):
        return 

    def draw_hero_icon(self, float_offset: float):
        # Draw hero icon (truly centered horizontally)
        icon_x = ViewConstants.CARD_X.value + (ViewConstants.CARD_WIDTH.value // 2) - (WelcomeConstants.HERO_ICON_SIZE.value // 2)
        icon_y = ViewConstants.CARD_Y.value + WelcomeConstants.HERO_ICON_Y_OFFSET.value + float_offset

        # Icon emoji (centered, drawn on top of palm tree)
        draw_texture(
            self.hero_icon[0],
            icon_x,
            icon_y,
            WelcomeConstants.HERO_ICON_SIZE.value,
            WelcomeConstants.HERO_ICON_SIZE.value
        )

    def draw_title(self, offsets: float):
        text = WelcomeConstants.TITLE_TEXT.value
        self.TITLE_WIDTH, _ = _measure_text(text, self.title_font)
        self.TITLE_X = ViewConstants.CARD_X.value + (ViewConstants.CARD_WIDTH.value // 2) - (self.TITLE_WIDTH // 2)
        title_x = self.TITLE_X
        title_y = ViewConstants.CARD_Y.value + WelcomeConstants.TITLE_Y_OFFSET.value

        self.text_renderer.font = self.title_font
        self.text_renderer.draw_text_over_image(
            text,
            title_x,
            title_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=WelcomeConstants.TEXT_TITLE.value,
        )

    def draw_subtitle(self, offsets: float):
        text = WelcomeConstants.SUBTITLE_TEXT.value
        self.SUBTITLE_WIDTH, _ = _measure_text(text, self.subtitle_font)
        self.SUBTITLE_X = self.TITLE_X + (self.TITLE_WIDTH // 2) - (self.SUBTITLE_WIDTH // 2)
        subtitle_y = ViewConstants.CARD_Y.value + WelcomeConstants.SUBTITLE_Y_OFFSET.value

        self.text_renderer.font = self.subtitle_font
        self.text_renderer.draw_text_over_image(
            text,
            self.SUBTITLE_X,
            subtitle_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=WelcomeConstants.TEXT_SUBTITLE.value,
        )

    def draw_eula(self):
        text = WelcomeConstants.EULA_TEXT.value
        text_w, text_h = _measure_text(text, self.eula_font)

        start_x = ViewConstants.CARD_X.value + (ViewConstants.CARD_WIDTH.value - text_w) // 2
        eula_y = ViewConstants.CARD_Y.value + WelcomeConstants.EULA_Y_OFFSET.value

        self.text_renderer.font = self.eula_font
        self.text_renderer.draw_text_over_image(
            text,
            start_x,
            eula_y,
            ViewConstants.WINDOW_WIDTH.value,
            ViewConstants.WINDOW_HEIGHT.value,
            color=WelcomeConstants.TEXT_LINK.value,
        )

        # Keep click bounds in sync for handle_click()
        self.eula_x = start_x
        self.eula_y = eula_y
        self.eula_width = text_w
        self.eula_height = text_h

    def draw(self):
        """Show the welcome screen with modern premium design."""
        # White card is drawn by background.py, just draw content

        # Calculate floating animation offset
        elapsed = time.time() - self.start_time
        float_offset = math.sin(elapsed * 2) * 5  # Float up/down 5 pixels
        offsets = get_offsets(WelcomeConstants.THICKNESS.value)

        self.draw_pillars()
        
        self.draw_hero_icon(float_offset)

        # Draw title as texture
        self.draw_title(offsets)

        # Draw subtitle as texture
        self.draw_subtitle(offsets)

        # Draw feature cards in 3x2 grid
        self._draw_feature_cards()

        # Draw EULA text at bottom
        self.draw_eula()

    def _draw_feature_cards(self):
        """Draw the grid of feature cards."""
        
        card_width = WelcomeConstants.FEATURE_CARD_WIDTH.value
        card_height = WelcomeConstants.FEATURE_CARD_HEIGHT.value
        gap = WelcomeConstants.FEATURE_CARD_GAP.value

        # Calculate grid start position (centered)
        grid_width = (card_width * 3) + (gap * 2)
        start_x = ViewConstants.CARD_X.value + (ViewConstants.CARD_WIDTH.value - grid_width) // 2
        start_y = ViewConstants.CARD_Y.value + WelcomeConstants.FEATURES_START_Y.value

   
        for idx, (title, texture) in enumerate(self.icon_textures.items()):

            row = idx // 3
            col = idx % 3

            x = start_x + (col * (card_width + gap))
            y = start_y + (row * (card_height + gap))

            # Feature card background
            draw_rect(
                x,
                y,
                card_width,
                card_height,
                WelcomeConstants.FEATURE_CARD_BG.value
            )

            icon_width = texture[1].width // WelcomeConstants.FEATURE_ICON_SCALE.value
            icon_height = texture[1].height // WelcomeConstants.FEATURE_ICON_SCALE.value
            icon_y = y + 20
            # Calculate icon dimensions and position first (used for title centering)

            icon_x = self.SUBTITLE_X + (self.SUBTITLE_WIDTH // 2) - (icon_width // 2)

            draw_texture(
                self.icon_textures[title][0],
                icon_x,
                icon_y,
                icon_width,
                icon_height
            )

            #self.draw_feature_titles(title, icon_x, y, idx, icon_y - 5, icon_width, icon_height)

    def draw_feature_titles(self, title, icon_x, y, idx, icon_y, icon_width, icon_height):
            # Feature title as texture (centered over icon)
            # Map title to texture key
            icon_center_x = icon_x + (icon_width // 2)
            
            texture = self.text_textures[title]

            title_width = texture[1].width/WelcomeConstants.FEATURE_TITLE_IMG_SCALE.value * .9
            title_height = texture[1].height/WelcomeConstants.FEATURE_TITLE_IMG_SCALE.value *.9

            text_center_width = (title_width // 2)

            title_x = icon_center_x - text_center_width
            title_y = y - WelcomeConstants.FEATURE_TEXT_Y_OFFSET.value



            # Draw feature title as texture
            draw_texture(
                texture[0],
                title_x,
                title_y,
                title_width,
                title_height
            )




    def handle_click(self, x: float, y: float) -> str:
        """Check if user clicked on something.

        Args:
            x: Where they clicked left-to-right
            y: Where they clicked top-to-bottom

        Returns:
            View name to switch to, or None
        """
        # Check if EULA text was clicked
        if hasattr(self, 'eula_x'):
            if (self.eula_x <= x <= self.eula_x + self.eula_width and
                self.eula_y <= y <= self.eula_y + self.eula_height):
                return "EULA"
        return None

    def handle_mouse_move(self, x: float, y: float):
        """Check if mouse moved over something (nothing here needs to know).

        Args:
            x: Where mouse is left-to-right
            y: Where mouse is top-to-bottom
        """
        pass  # Do nothing - this page doesn't care where the mouse is

    def handle_scroll(self, yoffset: float):
        """Check if user scrolled up or down (nothing to scroll here).
        
        Args:
            yoffset: How much they scrolled
        """
        pass  # Do nothing - this page doesn't scroll

    def handle_key(self, key, scancode, action, mods, window=None):
        """Check if user pressed a key (nothing here needs keys).

        Args:
            key: Which key they pressed
            scancode: Computer's number for that key
            action: Did they press down or let go
            mods: Were they holding Shift, Ctrl, etc.
        """
        pass  # Do nothing - this page doesn't use keyboard


