"""Original geometric drawings for model tests/screenshots; no real person or downloaded photo."""

import cv2
import numpy as np
from PySide6.QtGui import QImage


def cartoon_face():
    image = np.full((400, 400, 3), 220, np.uint8)
    cv2.ellipse(image, (200, 200), (95, 130), 0, 0, 360, (135, 175, 210), -1)
    cv2.ellipse(image, (200, 100), (90, 55), 0, 180, 360, (35, 40, 50), -1)
    for x in (163, 237):
        cv2.ellipse(image, (x, 171), (23, 10), 0, 0, 360, (245, 245, 245), -1)
        cv2.circle(image, (x, 171), 9, (80, 60, 40), -1)
        cv2.circle(image, (x, 171), 4, (0, 0, 0), -1)
        cv2.ellipse(image, (x, 150), (25, 7), 0, 180, 360, (40, 45, 55), 4)
    cv2.line(image, (200, 180), (190, 225), (90, 130, 170), 3)
    cv2.ellipse(image, (200, 225), (13, 5), 0, 0, 180, (90, 110, 130), 2)
    cv2.ellipse(image, (200, 260), (38, 13), 0, 0, 180, (50, 60, 120), 5)
    return image


def cartoon_pair():
    return np.concatenate((cartoon_face(), cartoon_face()), axis=1)


def as_qimage(array):
    height, width = array.shape[:2]
    return QImage(array.data, width, height, array.strides[0], QImage.Format.Format_BGR888).copy()
