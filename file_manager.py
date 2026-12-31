import os
import tkinter as tk
from tkinter import filedialog
from pdf_manager import merge_pdfs, split_pdfs, rearrange_pdf


class FileManager:
    def __init__(self):
        self.selected_files = []  # Stores full file paths in selection order

    def open_multiple_file_dialog(self, title: str = "Select PDF files to merge"):
        root = tk.Tk()
        root.withdraw()                    # Hide the blank Tk window
        root.attributes("-topmost", True)  # Keep dialog above the GLFW window
        paths = filedialog.askopenfilenames(
            title=title,
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        root.destroy()

        # Append new selections without duplicating already-added files
        for path in paths:
            if path not in self.selected_files:
                self.selected_files.append(path)

    def open_single_file_dialog(self, title: str = "Select a PDF file"):
        root = tk.Tk()
        root.withdraw()                    # Hide the blank Tk window
        root.attributes("-topmost", True)  # Keep dialog above the GLFW window
        path = filedialog.askopenfilename(
            title=title,
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        root.destroy()

        if path:
            self.selected_files = [path]

    def merge(self):
        """Prompt for a save location and merge self.selected_files in order."""
        if len(self.selected_files) < 2:
            return None

        output_path = self.save_pdf(title="Save merged PDF as")
        if not output_path:
            return None

        return merge_pdfs(self.selected_files, output_path)

    def save_pdf(self, title: str = "Save PDF as", default_name: str = "merged.pdf"):
        """Open a Save dialog and return the chosen .pdf path, or None if cancelled."""
        root = tk.Tk()
        root.withdraw()                    # Hide the blank Tk window
        root.attributes("-topmost", True)  # Keep dialog above the GLFW window
        output_path = filedialog.asksaveasfilename(
            title=title,
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        root.destroy()

        return output_path or None

    def split(self, page_numbers_to_split: list[int]):
        """Prompt for an output folder/base name and split the selected PDF."""
        if not self.selected_files or not page_numbers_to_split:
            return None

        base_name = os.path.splitext(os.path.basename(self.selected_files[0]))[0]
        output_path = self.save_pdf(
            title="Choose output folder and base name for split PDFs",
            default_name=f"{base_name}_split.pdf",
        )
        if not output_path:
            return None

        return split_pdfs(self.selected_files[0], output_path, page_numbers_to_split)

    def rearrange(self, page_order: list[int]):
        """Prompt for a save location and save the selected PDF with reordered pages."""
        if not self.selected_files or not page_order:
            return None

        base_name = os.path.splitext(os.path.basename(self.selected_files[0]))[0]
        output_path = self.save_pdf(
            title="Save rearranged PDF as",
            default_name=f"{base_name}_rearranged.pdf",
        )
        if not output_path:
            return None

        return rearrange_pdf(self.selected_files[0], output_path, page_order)
