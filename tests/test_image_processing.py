import numpy as np
from PIL import Image

from image_processing import change_channel_intensity


def test_change_channel_intensity_clips_values():
    image = Image.fromarray(np.array([[[100, 120, 200]]], dtype=np.uint8), mode="RGB")
    result = change_channel_intensity(image, 1.5, 0.5, 2.0)
    assert np.asarray(result).tolist() == [[[150, 60, 255]]]
