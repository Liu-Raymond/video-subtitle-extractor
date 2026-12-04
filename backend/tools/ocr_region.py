"""Crop model inputs while keeping all public OCR coordinates video-relative."""
import math

import numpy as np


def crop_to_area(image, area=None):
    if area is None:
        return image, 0, 0
    height, width = image.shape[:2]
    xmin, xmax = sorted((area.xmin, area.xmax))
    ymin, ymax = sorted((area.ymin, area.ymax))
    left = max(0, min(width, math.floor(xmin)))
    top = max(0, min(height, math.floor(ymin)))
    right = max(0, min(width, math.ceil(xmax)))
    bottom = max(0, min(height, math.ceil(ymax)))
    if right <= left or bottom <= top:
        raise ValueError('Subtitle selection is empty or outside the video')
    return np.ascontiguousarray(image[top:bottom, left:right]), left, top
