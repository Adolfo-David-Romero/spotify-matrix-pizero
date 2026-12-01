from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageOps

# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ARTWORK_DIR = PROJECT_ROOT / ".cache" / "artwork"

IMAGE_SIZE = (64, 64)


# --------------------------------------------------
# Album artwork processor
# --------------------------------------------------


class AlbumArt:

    def __init__(self, size=IMAGE_SIZE):

        self.size = size

        ARTWORK_DIR.mkdir(parents=True, exist_ok=True)

    # ----------------------------------------------
    # Download artwork
    # ----------------------------------------------

    def download(self, artwork_url):

        if not artwork_url:
            raise ValueError("No artwork URL provided.")

        response = requests.get(artwork_url, timeout=20)

        response.raise_for_status()

        return Image.open(BytesIO(response.content)).convert("RGB")

    # ----------------------------------------------
    # Crop and resize artwork
    # ----------------------------------------------

    def process(self, image):

        # Crop the image to a centered square.
        image = ImageOps.fit(
            image, self.size, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5)
        )

        return image

    # ----------------------------------------------
    # Download and process artwork
    # ----------------------------------------------

    def get_artwork(self, artwork_url):

        image = self.download(artwork_url)

        return self.process(image)

    # ----------------------------------------------
    # Save processed artwork
    # ----------------------------------------------

    def save(self, image, filename="current_artwork.png"):

        output_path = ARTWORK_DIR / filename

        image.save(output_path, format="PNG")

        return output_path

    # ----------------------------------------------
    # Complete artwork workflow
    # ----------------------------------------------

    def download_and_save(self, artwork_url):

        image = self.get_artwork(artwork_url)

        return self.save(image)
