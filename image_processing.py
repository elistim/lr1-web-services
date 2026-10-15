"""Image processing routines for laboratory work 1, variant 9."""
from pathlib import Path

import numpy as np
from PIL import Image


def load_rgb_image(path: str | Path) -> Image.Image:
    """Open an image and convert it to RGB regardless of the source mode."""
    with Image.open(path) as image:
        return image.convert("RGB")


def change_channel_intensity(
    image: Image.Image,
    red_factor: float = 1.0,
    green_factor: float = 1.0,
    blue_factor: float = 1.0,
) -> Image.Image:
    """Multiply R, G and B channels by user-selected factors."""
    factors = np.array(
        [red_factor, green_factor, blue_factor],
        dtype=np.float32,
    )
    data = np.asarray(image, dtype=np.float32)
    changed = np.clip(data * factors, 0, 255).astype(np.uint8)
    return Image.fromarray(changed, mode="RGB")
