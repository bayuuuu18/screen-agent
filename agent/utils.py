"""
Utility helpers: image processing, coordinate math, logging setup.
"""

import os
import sys
import logging
import math
from typing import Tuple, Optional

from PIL import Image


def setup_logger(name: str, level: Optional[int] = None) -> logging.Logger:
    """Create a configured logger.

    Args:
        name: Logger name (typically __name__).
        level: Logging level (default: INFO, or DEBUG if SCREEN_AGENT_DEBUG=1).

    Returns:
        Configured logger.
    """
    if level is None:
        level = logging.DEBUG if os.getenv("SCREEN_AGENT_DEBUG") else logging.INFO

    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(
            logging.Formatter(
                "[%(asctime)s] %(name)s %(levelname)s: %(message)s",
                datefmt="%H:%M:%S",
            )
        )
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to max length with ellipsis.

    Args:
        text: Input text.
        max_length: Maximum length before truncation.

    Returns:
        Truncated string.
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def scale_coordinates(
    x: int, y: int,
    from_size: Tuple[int, int],
    to_size: Tuple[int, int],
) -> Tuple[int, int]:
    """Scale coordinates from one resolution to another.

    Args:
        x, y: Source coordinates.
        from_size: (width, height) of source space.
        to_size: (width, height) of target space.

    Returns:
        (x, y) in target space.
    """
    if from_size == to_size:
        return x, y
    scale_x = to_size[0] / from_size[0]
    scale_y = to_size[1] / from_size[1]
    return int(x * scale_x), int(y * scale_y)


def clamp_coordinates(x: int, y: int, width: int, height: int) -> Tuple[int, int]:
    """Clamp coordinates to be within bounds.

    Args:
        x, y: Coordinates.
        width, height: Screen dimensions.

    Returns:
        Clamped (x, y).
    """
    return max(0, min(x, width - 1)), max(0, min(y, height - 1))


def point_in_rect(
    px: int, py: int,
    rx: int, ry: int,
    rw: int, rh: int,
) -> bool:
    """Check if a point is inside a rectangle.

    Args:
        px, py: Point coordinates.
        rx, ry: Rectangle top-left.
        rw, rh: Rectangle width and height.

    Returns:
        True if point is in rect.
    """
    return rx <= px <= rx + rw and ry <= py <= ry + rh


def distance(p1: Tuple[int, int], p2: Tuple[int, int]) -> float:
    """Euclidean distance between two points.

    Args:
        p1: (x, y) of first point.
        p2: (x, y) of second point.

    Returns:
        Distance in pixels.
    """
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def image_to_bytes(img: Image.Image, format: str = "PNG") -> bytes:
    """Convert PIL Image to bytes.

    Args:
        img: PIL Image.
        format: Output format ('PNG', 'JPEG', etc.).

    Returns:
        Image as bytes.
    """
    import io
    buf = io.BytesIO()
    img.save(buf, format=format)
    return buf.getvalue()


def crop_image(
    img: Image.Image, x: int, y: int, width: int, height: int
) -> Image.Image:
    """Crop an image to a region.

    Args:
        img: Source image.
        x, y: Top-left corner.
        width, height: Region size.

    Returns:
        Cropped image.
    """
    return img.crop((x, y, x + width, y + height))


def load_env() -> dict:
    """Load environment variables from .env file.

    Returns:
        Dict of key=value pairs found in .env.
    """
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    env = {}
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def init_env():
    """Initialize environment variables from .env file if not already set."""
    env = load_env()
    for key, value in env.items():
        if key not in os.environ:
            os.environ[key] = value
