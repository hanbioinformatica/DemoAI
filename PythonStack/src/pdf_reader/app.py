import argparse
from io import BytesIO
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pymupdf
from PIL import Image, ImageTk


class PDFReader:
    def __init__(self, root: tk.Tk, initial_file: str | None = None) -> None:
        self.root = root
        self.document: pymupdf.Document | None = None
        self.page_index = 0
        self.zoom = 1.0
        self._page_image: ImageTk.PhotoImage | None = None

        root.title("PythonStack PDF Reader")
        root.geometry("900x700")
        root.minsize(480, 360)

        toolbar = ttk.Frame(root, padding=8)
        toolbar.pack(fill=tk.X)

        self.open_button = ttk.Button(toolbar, text="PDF openen", command=self.open_dialog)
        self.open_button.pack(side=tk.LEFT)
        self.previous_button = ttk.Button(toolbar, text="Vorige", command=self.previous_page)
        self.previous_button.pack(side=tk.LEFT, padx=(8, 0))
        self.next_button = ttk.Button(toolbar, text="Volgende", command=self.next_page)
        self.next_button.pack(side=tk.LEFT, padx=(4, 0))
        self.page_label = ttk.Label(toolbar, text="Geen PDF geopend", width=18, anchor=tk.CENTER)
        self.page_label.pack(side=tk.LEFT, padx=8)
        ttk.Button(toolbar, text="−", width=3, command=lambda: self.change_zoom(-0.25)).pack(
            side=tk.RIGHT
        )
        self.zoom_label = ttk.Label(toolbar, text="100%", width=6, anchor=tk.CENTER)
        self.zoom_label.pack(side=tk.RIGHT)
        ttk.Button(toolbar, text="+", width=3, command=lambda: self.change_zoom(0.25)).pack(
            side=tk.RIGHT
        )

        viewer = ttk.Frame(root)
        viewer.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(viewer, background="#555555", highlightthickness=0)
        vertical_scrollbar = ttk.Scrollbar(viewer, orient=tk.VERTICAL, command=self.canvas.yview)
        horizontal_scrollbar = ttk.Scrollbar(
            viewer, orient=tk.HORIZONTAL, command=self.canvas.xview
        )
        self.canvas.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        viewer.rowconfigure(0, weight=1)
        viewer.columnconfigure(0, weight=1)

        root.bind("<Control-o>", lambda _event: self.open_dialog())
        root.bind("<Left>", lambda _event: self.previous_page())
        root.bind("<Right>", lambda _event: self.next_page())
        root.bind("<plus>", lambda _event: self.change_zoom(0.25))
        root.bind("<minus>", lambda _event: self.change_zoom(-0.25))
        root.bind_all("<MouseWheel>", self._on_mousewheel)
        root.bind_all("<Button-4>", lambda _event: self._scroll_document(-1))
        root.bind_all("<Button-5>", lambda _event: self._scroll_document(1))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._update_controls()

        if initial_file:
            self.open_file(initial_file)

    def open_dialog(self) -> None:
        path = filedialog.askopenfilename(
            title="PDF openen",
            filetypes=[("PDF-bestanden", "*.pdf"), ("Alle bestanden", "*")],
        )
        if path:
            self.open_file(path)

    def open_file(self, path: str) -> None:
        try:
            document = pymupdf.open(path)
            if not document.is_pdf or document.page_count == 0:
                document.close()
                raise ValueError("Dit bestand bevat geen leesbare PDF-pagina's.")
        except (OSError, ValueError, pymupdf.FileDataError) as error:
            messagebox.showerror("PDF openen mislukt", str(error), parent=self.root)
            return

        if self.document is not None:
            self.document.close()
        self.document = document
        self.page_index = 0
        self.zoom = 1.0
        self.root.title(f"{Path(path).name} - PythonStack PDF Reader")
        self._render_page()

    def previous_page(self) -> None:
        if self.document is not None and self.page_index > 0:
            self.page_index -= 1
            self._render_page()

    def next_page(self) -> None:
        if self.document is not None and self.page_index < self.document.page_count - 1:
            self.page_index += 1
            self._render_page()

    def change_zoom(self, amount: float) -> None:
        new_zoom = min(3.0, max(0.5, self.zoom + amount))
        if self.document is not None and new_zoom != self.zoom:
            self.zoom = new_zoom
            self._render_page()

    def _on_mousewheel(self, event: tk.Event) -> str:
        if event.delta == 0:
            return "break"
        direction = -1 if event.delta > 0 else 1
        units = max(1, abs(event.delta) // 120) * 3
        return self._scroll_document(direction, units)

    def _scroll_document(self, direction: int, units: int = 3) -> str:
        top, bottom = self.canvas.yview()
        if direction > 0:
            if bottom >= 0.999:
                self.next_page()
            else:
                self.canvas.yview_scroll(units, "units")
        elif top <= 0.001:
            self.previous_page()
        else:
            self.canvas.yview_scroll(-units, "units")
        return "break"

    def _render_page(self) -> None:
        if self.document is None:
            return

        try:
            page = self.document.load_page(self.page_index)
            pixmap = page.get_pixmap(
                matrix=pymupdf.Matrix(self.zoom, self.zoom), alpha=False
            )
            image = Image.open(BytesIO(pixmap.tobytes("png")))
            self._page_image = ImageTk.PhotoImage(image)
        except (RuntimeError, ValueError, OSError) as error:
            messagebox.showerror("Pagina weergeven mislukt", str(error), parent=self.root)
            return

        margin = 20
        self.canvas.delete("all")
        self.canvas.create_image(margin, margin, anchor=tk.NW, image=self._page_image)
        self.canvas.configure(
            scrollregion=(0, 0, pixmap.width + margin * 2, pixmap.height + margin * 2)
        )
        self.page_label.configure(text=f"{self.page_index + 1} / {self.document.page_count}")
        self.zoom_label.configure(text=f"{round(self.zoom * 100)}%")
        self._update_controls()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def _update_controls(self) -> None:
        has_document = self.document is not None
        self.previous_button.configure(
            state=tk.NORMAL if has_document and self.page_index > 0 else tk.DISABLED
        )
        self.next_button.configure(
            state=(
                tk.NORMAL
                if has_document and self.page_index < self.document.page_count - 1
                else tk.DISABLED
            )
        )

    def close(self) -> None:
        if self.document is not None:
            self.document.close()
        self.root.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(description="Open and read PDF files.")
    parser.add_argument("file", nargs="?", help="PDF-bestand om direct te openen")
    args = parser.parse_args()

    root = tk.Tk()
    PDFReader(root, args.file)
    root.mainloop()


if __name__ == "__main__":
    main()
