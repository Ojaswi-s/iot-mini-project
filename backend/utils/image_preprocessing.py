from pathlib import Path
import cv2
import numpy as np


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """Convert a BGR/RGB image to single-channel grayscale."""
    if image.ndim == 2:
        return image
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def enhance_contrast(gray: np.ndarray) -> np.ndarray:
    """Improve contrast for low-light or unevenly lit pages using CLAHE."""
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def binarize_image(gray: np.ndarray) -> np.ndarray:
    """Denoise and apply adaptive thresholding for crisp text extraction."""
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    return cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )


def deskew_image(image: np.ndarray) -> np.ndarray:
    """Estimate text skew angle and rotate the image to straighten lines."""
    # Invert so foreground text pixels are non-zero
    inverted = cv2.bitwise_not(image) if np.mean(image) > 127 else image.copy()
    coords = np.column_stack(np.where(inverted > 0))
    if len(coords) < 20:
        return image

    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    # Skip negligible or extreme angles to avoid corrupting layout
    if abs(angle) < 0.5 or abs(angle) > 45:
        return image

    height, width = image.shape[:2]
    center = (width // 2, height // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        image,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    _, binary_rotated = cv2.threshold(rotated, 127, 255, cv2.THRESH_BINARY)
    return binary_rotated


def preprocess_image(image_path: str) -> np.ndarray:
    """Load an image from disk and run grayscale, contrast, binarization, and deskewing."""
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image file not found: {image_path}")

    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f"Unable to decode image file: {image_path}")

    gray = to_grayscale(image)
    enhanced = enhance_contrast(gray)
    binary = binarize_image(enhanced)
    return deskew_image(binary)
