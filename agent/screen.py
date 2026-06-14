"""
Screen capture module: full screen, region, active window.
Converts to base64 for vision APIs. Includes OCR text extraction.
"""

import io
import base64
from typing import Optional, Tuple

from PIL import Image
import mss
import mss.tools

from agent.utils import setup_logger

logger = setup_logger(__name__)

# Try importing pytesseract for OCR — it's optional
try:
    import pytesseract
    HAS_OCR = True
except ImportError:
    HAS_OCR = False
    logger.info("pytesseract not installed — OCR features disabled")


class ScreenCapture:
    """Captures screenshots from the desktop using mss (fast, cross-platform)."""

    def __init__(self, scale: float = 0.5, quality: int = 80):
        """
        Args:
            scale: Scale factor for resizing screenshots before sending to API.
                   0.5 = half resolution (faster, cheaper API calls).
            quality: JPEG quality (1-100) for base64 encoding.
        """
        self.scale = scale
        self.quality = quality
        self._sct = mss.mss()

    def capture_full(self) -> Image.Image:
        """Capture the full primary monitor.

        Returns:
            PIL Image of the full screen.
        """
        monitor = self._sct.monitors[1]  # primary monitor
        screenshot = self._sct.grab(monitor)
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        logger.debug(f"Captured full screen: {img.size}")
        return img

    def capture_region(
        self, x: int, y: int, width: int, height: int
    ) -> Image.Image:
        """Capture a specific region of the screen.

        Args:
            x, y: Top-left corner coordinates.
            width, height: Size of the region.

        Returns:
            PIL Image of the region.
        """
        region = {"left": x, "top": y, "width": width, "height": height}
        screenshot = self._sct.grab(region)
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        logger.debug(f"Captured region ({x},{y},{width},{height})")
        return img

    def capture_active_window(self) -> Image.Image:
        """Capture just the currently active/focused window.

        Returns:
            PIL Image of the active window.

        Raises:
            RuntimeError: If unable to detect the active window.
        """
        try:
            import pygetwindow as gw
            active = gw.getActiveWindow()
            if active:
                left, top = active.left, active.top
                width, height = active.width, active.height
                return self.capture_region(left, top, width, height)
        except ImportError:
            logger.warning("pygetwindow not available for active window capture")
        except Exception as e:
            logger.warning(f"Active window detection failed: {e}")

        # Fallback to full screen
        logger.info("Falling back to full screen capture")
        return self.capture_full()

    def capture_monitor(self, monitor_index: int = 1) -> Image.Image:
        """Capture a specific monitor by index.

        Args:
            monitor_index: 1-based monitor index (1 = primary).

        Returns:
            PIL Image of the monitor.
        """
        monitors = self._sct.monitors
        if monitor_index < 1 or monitor_index >= len(monitors):
            logger.warning(f"Monitor {monitor_index} not found, using primary")
            monitor_index = 1
        monitor = monitors[monitor_index]
        screenshot = self._sct.grab(monitor)
        return Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")

    def get_screen_size(self) -> Tuple[int, int]:
        """Get the primary monitor resolution.

        Returns:
            (width, height) tuple.
        """
        monitor = self._sct.monitors[1]
        return monitor["width"], monitor["height"]

    def get_all_monitors(self) -> list:
        """Get info about all monitors.

        Returns:
            List of dicts with monitor info.
        """
        return [
            {"index": i, "left": m["left"], "top": m["top"],
             "width": m["width"], "height": m["height"]}
            for i, m in enumerate(self._sct.monitors)
        ]

    def resize(self, img: Image.Image, scale: Optional[float] = None) -> Image.Image:
        """Resize an image by the scale factor.

        Args:
            img: Source image.
            scale: Scale factor (None = use default).

        Returns:
            Resized image.
        """
        s = scale if scale is not None else self.scale
        if s == 1.0:
            return img
        new_size = (int(img.width * s), int(img.height * s))
        return img.resize(new_size, Image.LANCZOS)

    def to_base64(self, img: Image.Image, scale: Optional[float] = None) -> str:
        """Convert image to base64 JPEG string for API calls.

        Args:
            img: Source image.
            scale: Optional resize factor before encoding.

        Returns:
            Base64 encoded string.
        """
        img = self.resize(img, scale)
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=self.quality)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def to_base64_url(self, img: Image.Image, scale: Optional[float] = None) -> str:
        """Convert image to a data URL for API calls.

        Returns:
            data:image/jpeg;base64,... string.
        """
        b64 = self.to_base64(img, scale)
        return f"data:image/jpeg;base64,{b64}"

    def extract_text(self, img: Optional[Image.Image] = None) -> str:
        """Extract text from screenshot using OCR.

        Args:
            img: Source image (takes screenshot if None).

        Returns:
            Extracted text string.
        """
        if not HAS_OCR:
            return "[OCR not available — install pytesseract]"

        if img is None:
            img = self.capture_full()

        try:
            text = pytesseract.image_to_string(img)
            return text.strip()
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return f"[OCR error: {e}]"

    def find_text_on_screen(self, search_text: str) -> Optional[Tuple[int, int, int, int]]:
        """Find the bounding box of text on screen using OCR.

        Args:
            search_text: Text to search for.

        Returns:
            (x, y, width, height) of the found text, or None.
        """
        if not HAS_OCR:
            return None

        img = self.capture_full()
        try:
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            for i, text in enumerate(data["text"]):
                if search_text.lower() in text.lower():
                    x = data["left"][i]
                    y = data["top"][i]
                    w = data["width"][i]
                    h = data["height"][i]
                    logger.info(f"Found '{search_text}' at ({x},{y},{w},{h})")
                    return (x, y, w, h)
        except Exception as e:
            logger.error(f"Text search failed: {e}")

        return None
