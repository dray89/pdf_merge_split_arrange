
# Arrange

<img width="1015" height="803" alt="Screenshot 2026-12-29 090347" src="https://github.com/user-attachments/assets/4a2b735a-7429-4f23-bda7-6c59008797fd" />
<img width="1021" height="806" alt="Screenshot 2026-12-29 170415" src="https://github.com/user-attachments/assets/66aa4ab8-c29f-43d6-9b05-8aadd7b66463" />
<img width="1017" height="803" alt="Screenshot 2026-12-29 154256" src="https://github.com/user-attachments/assets/e28064ac-b0e3-4159-bacf-dd90390e30e9" />

**Arrange** is a lightweight desktop PDF utility built with Python, OpenGL, GLFW, and PyMuPDF (`pymupdf`). It runs locally on your machine with a custom GPU-rendered card interface for merging, splitting, and arranging PDF files.

## Features

### Currently Implemented
- **Welcome Screen (`welcome.py`)** — 3D-rendered floating app icon and decorative pillar cutouts revealing the live background texture, rendered title/subtitle text, and a link to the EULA screen.
- **Shared Manipulation View (`view_base_class.py`)** — Common base class (`PdfViewBase`) inherited by `Merge`, `Split`, and `Arrange`:
  - 3D-rendered background-cutout buttons (`draw_3d_bg_cutout_button`) with drop shadows, bevel highlights, and visible press/release depression feedback supporting single- or multi-file selection via native OS dialogs (`tkinter.filedialog`).
  - **4-column PDF thumbnail grid** rendering the first page of each selected PDF using PyMuPDF, cached as OpenGL textures.
  - **Drag-and-drop reordering** with a drop-slot highlight, floating dragged preview, and in-place reordering of `file_manager.selected_files`.
  - **Vertical scrolling** with card scissor clipping and scrollbar managed by `app.py`.
- **PDF Merging (`pdf_manager.py`, `file_manager.py`, `merge.py`)** — Combines selected PDFs in their chosen order using `pymupdf` (`merge_pdfs()` and `FileManager.merge()` with a Save dialog).
- **EULA Screen (`eula.py`)** — Displays the End User License Agreement with a back button returning to the welcome screen.

### In Progress
- **Split View (`split.py`)** — Inherits the file selector and thumbnail grid; page-splitting logic (`FileManager.split()`) is stubbed.
- **Arrange View (`arrange.py`)** — Inherits the file selector and thumbnail grid; page-level reordering/rotation logic (`FileManager.rearrange()`) is stubbed.
- **History View (`history.py`)** — Template stub ready for operation history tracking.

## Tech Stack
- **Python 3**
- **GLFW** (`glfw`) — Window management and input callbacks (click, release, mouse move, trackpad/wheel scroll, keyboard)
- **PyOpenGL** (`PyOpenGL`) & **PyGLM** (`pyglm`) — Custom 2D card, texture, and cutout rendering
- **PyMuPDF** (`pymupdf`) — Rendering PDF pages to bitmaps and merging documents
- **Pillow** (`pillow`) & **NumPy** (`numpy`) — Text/image handling and pixel buffer conversion
- **Tkinter** (standard library) — Lightweight native OS open/save file dialogs

## Getting Started

### 1. Install dependencies
```bash
pip install -r requirements.txt
pip install pymupdf
```

> Make sure your environment uses `pymupdf` (not the deprecated `fitz` import).

### 2. Run the app
```bash
python app.py
```

## Project Structure

```text
pdf_arranger_project/
├── app.py                  # Main loop, event callbacks, scissor clipping & scrollbar
├── view_manager.py         # View registry and screen switching
├── view_base_class.py      # PdfViewBase: shared button, thumbnail grid & drag-and-drop
├── file_manager.py         # Native open/save dialogs and selected file list
├── pdf_manager.py          # PyMuPDF page-to-texture rendering & merge_pdfs()
├── welcome.py              # Welcome screen with 3D icon, pillar cutouts & EULA link
├── merge.py                # Merge view (multi-file selection & drag-to-reorder)
├── split.py                # Split view (in progress)
├── arrange.py              # Arrange view (in progress)
├── history.py              # History view (stub)
├── eula.py                 # End User License Agreement screen
├── menu.py                 # Sidebar navigation menu
├── background.py           # Background texture and white card container
├── render_text.py          # Pillow-to-OpenGL text renderer
├── scrollbar.py            # Reusable scrollbar helper
├── helpers.py              # Drawing utilities, text measurement, draw_bg_cutout_rect() & draw_3d_bg_cutout_button()
├── gl_wrapper.py           # OpenGL wrapper and texture helpers
├── glfw_wrapper.py         # GLFW wrapper
├── gui.py                  # Window initialization
├── icon.py                 # App icon handling
├── view_constants.py       # Shared window, card, font & scrollbar constants
├── requirements.txt        # Python dependencies
└── Assets/                 # Background images, icons, and font assets
```

## Notes
- Drag-and-drop reordering modifies `file_manager.selected_files` in place; cached textures in `self.thumbnails` are keyed by file path so pages are not re-rendered when reordered.
- Scrolling is owned by `app.py`, which queries `get_content_height()` on the active view, translates the OpenGL matrix, clips content to the card area, and draws the scrollbar when content exceeds the card height.
- In `render_text.py`, `draw_text_over_image()` expects texture cleanup (`glDeleteTextures([tex_id])`) when creating per-frame text textures to avoid GPU memory growth.
