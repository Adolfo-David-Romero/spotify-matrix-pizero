import os
import platform
import time

from PIL import Image

# --------------------------------------------------
# Configuration
# --------------------------------------------------

IMAGE_SIZE = (64, 64)

IS_RASPBERRY_PI = platform.system() == "Linux" and os.path.exists(
    "/proc/device-tree/model"
)


# --------------------------------------------------
# Matrix Display
# --------------------------------------------------


class MatrixDisplay:

    def __init__(self, preview=False):

        self.preview = preview
        self.matrix = None
        self.current_image = None

        if self.preview:
            self._initialize_preview()

        elif IS_RASPBERRY_PI:
            self._initialize_matrix()

        else:
            raise RuntimeError(
                "This computer is not a Raspberry Pi. "
                "Use MatrixDisplay(preview=True) on Windows."
            )

    def process_events(self):

        if not self.preview:
            return True

        try:
            self.root.update_idletasks()
            self.root.update()
            return True

        except self.tk.TclError:
            return False

    # ----------------------------------------------
    # Windows preview
    # ----------------------------------------------

    def _initialize_preview(self):

        import tkinter as tk
        from PIL import ImageTk

        self.tk = tk
        self.ImageTk = ImageTk

        self.root = tk.Tk()
        self.root.title("Spotify Album Art Preview")

        # Scale the 64x64 image for easier viewing.
        self.preview_size = 512

        self.label = tk.Label(self.root, background="black", borderwidth=0)

        self.label.pack()

        self.root.geometry(f"{self.preview_size}x{self.preview_size}")

        self.root.resizable(False, False)

    # ----------------------------------------------
    # Raspberry Pi RGB matrix
    # ----------------------------------------------

    def _initialize_matrix(self):

        from rgbmatrix import RGBMatrix, RGBMatrixOptions

        options = RGBMatrixOptions()

        options.rows = 64
        options.cols = 64
        options.chain_length = 1
        options.parallel = 1

        options.hardware_mapping = "adafruit-hat"

        # These settings match your previous working setup.
        options.gpio_slowdown = 4
        options.disable_hardware_pulsing = True

        self.matrix = RGBMatrix(options=options)

    # ----------------------------------------------
    # Display artwork
    # ----------------------------------------------

    def show(self, image):

        image = image.convert("RGB").resize(IMAGE_SIZE)

        self.current_image = image.copy()

        if self.preview:
            self._show_preview(image)

        else:
            self._show_matrix(image)

    # ----------------------------------------------
    # Show image in Windows preview
    # ----------------------------------------------

    def _show_preview(self, image):

        resized = image.resize(
            (self.preview_size, self.preview_size), Image.Resampling.NEAREST
        )

        self.photo = self.ImageTk.PhotoImage(resized)

        self.label.configure(image=self.photo)

        self.root.update_idletasks()
        self.root.update()

    # ----------------------------------------------
    # Show image on RGB LED matrix
    # ----------------------------------------------

    def _show_matrix(self, image):

        self.matrix.SetImage(image)

    # ----------------------------------------------
    # Keep preview window open
    # ----------------------------------------------

    def run(self):

        if self.preview:
            self.root.mainloop()

        else:
            try:
                while True:
                    time.sleep(1)

            except KeyboardInterrupt:
                self.close()

    # ----------------------------------------------
    # Clear display
    # ----------------------------------------------

    def clear(self):

        if self.preview:
            self.label.configure(image="")
            self.photo = None

        elif self.matrix:
            self.matrix.Clear()

        self.current_image = None

    # ----------------------------------------------
    # Close display
    # ----------------------------------------------

    def close(self):

        if self.preview:
            try:
                self.root.destroy()
            except self.tk.TclError:
                pass

        elif self.matrix:
            self.matrix.Clear()
            self.matrix = None
