"""
Vision AI integration: analyze screenshots, detect UI elements, read text,
understand layout. Supports OpenAI GPT-4o and local models via Ollama.
"""

import os
import json
import re
from typing import Optional, Tuple, List, Dict, Any

from PIL import Image

from agent.screen import ScreenCapture
from agent.utils import setup_logger

logger = setup_logger(__name__)


VISION_SYSTEM_PROMPT = """You are a computer vision assistant that analyzes screenshots.
You help an AI desktop agent understand what's on screen so it can control the computer.

When analyzing a screenshot:
1. Describe ALL visible UI elements (buttons, text fields, menus, icons, links).
2. Report the approximate position of each element as percentage of screen width/height.
3. Read any visible text accurately.
4. Note the current application and its state.
5. Identify the operating system.

Be precise and factual. This information will be used to control the computer."""

FIND_ELEMENT_PROMPT = """Look at this screenshot carefully. Find the UI element described as: "{target}"

Return ONLY a JSON object with the element's center coordinates as percentages of screen size:
{{"x_pct": 0.XX, "y_pct": 0.XX, "found": true, "confidence": 0.XX, "description": "..."}}

If you cannot find the element, return:
{{"x_pct": 0.0, "y_pct": 0.0, "found": false, "confidence": 0.0, "description": "not found"}}

Return ONLY the JSON object, no other text."""


class VisionAnalyzer:
    """Analyzes screenshots using vision-capable LLMs (GPT-4o, Ollama/LLaVA)."""

    def __init__(
        self,
        provider: str = "openai",
        model: Optional[str] = None,
        ollama_url: Optional[str] = None,
    ):
        """
        Args:
            provider: 'openai' or 'ollama'.
            model: Model name (default: gpt-4o for OpenAI, llava for Ollama).
            ollama_url: Base URL for Ollama API.
        """
        self.provider = provider.lower()
        self.screen = ScreenCapture()

        if self.provider == "openai":
            self.model = model or "gpt-4o"
            try:
                from openai import OpenAI
                self.client = OpenAI()
            except ImportError:
                raise ImportError("openai package required. pip install openai")
        elif self.provider == "ollama":
            self.model = model or "llava"
            self.ollama_url = ollama_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        else:
            raise ValueError(f"Unknown provider: {provider}. Use 'openai' or 'ollama'.")

    def analyze_screenshot(
        self, img: Image.Image, prompt: str, system_prompt: Optional[str] = None
    ) -> Optional[str]:
        """Analyze a screenshot with a vision model.

        Args:
            img: PIL Image to analyze.
            prompt: Question/instruction about the image.
            system_prompt: Optional system prompt override.

        Returns:
            Model's response text, or None on failure.
        """
        base64_img = self.screen.to_base64(img)

        if self.provider == "openai":
            return self._analyze_openai(base64_img, prompt, system_prompt)
        else:
            return self._analyze_ollama(base64_img, prompt)

    def _analyze_openai(
        self, base64_img: str, prompt: str, system_prompt: Optional[str] = None
    ) -> Optional[str]:
        """Analyze via OpenAI GPT-4o Vision API."""
        try:
            sys = system_prompt or VISION_SYSTEM_PROMPT
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": sys},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_img}",
                                    "detail": "low",
                                },
                            },
                        ],
                    },
                ],
                max_tokens=1000,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI vision error: {e}")
            return None

    def _analyze_ollama(self, base64_img: str, prompt: str) -> Optional[str]:
        """Analyze via Ollama local model."""
        try:
            import requests

            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": [base64_img],
                    "stream": False,
                },
                timeout=120,
            )
            response.raise_for_status()
            return response.json().get("response", "")
        except Exception as e:
            logger.error(f"Ollama vision error: {e}")
            return None

    def find_element(self, img: Image.Image, target: str) -> Optional[Tuple[int, int]]:
        """Find a UI element on screen and return its pixel coordinates.

        Args:
            img: Screenshot as PIL Image.
            target: Description of the element to find (e.g., "search button", "address bar").

        Returns:
            (x, y) pixel coordinates, or None if not found.
        """
        prompt = FIND_ELEMENT_PROMPT.format(target=target)
        response = self.analyze_screenshot(img, prompt)

        if not response:
            return None

        # Parse JSON from response
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{[^}]+\}', response)
            if json_match:
                data = json.loads(json_match.group())
            else:
                return None

            if not data.get("found", False):
                logger.warning(f"Element not found: {target}")
                return None

            x_pct = data.get("x_pct", 0)
            y_pct = data.get("y_pct", 0)

            # Convert percentage to pixel coordinates
            screen_w, screen_h = self.screen.get_screen_size()
            x = int(x_pct * screen_w)
            y = int(y_pct * screen_h)

            logger.info(f"Found '{target}' at ({x}, {y}) [{x_pct:.1%}, {y_pct:.1%}]")
            return (x, y)

        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse element location: {e}")
            return None

    def detect_ui_elements(self, img: Image.Image) -> List[Dict[str, Any]]:
        """Detect all UI elements on screen.

        Args:
            img: Screenshot as PIL Image.

        Returns:
            List of element dicts with keys: type, text, x_pct, y_pct, width_pct, height_pct.
        """
        prompt = """Analyze this screenshot and list ALL visible UI elements.
Return a JSON array where each element has:
- "type": button/field/text/icon/link/menu/tab/window/checkbox/radio/dropdown/other
- "text": visible text (or empty string)
- "x_pct": center x as percentage (0.0-1.0)
- "y_pct": center y as percentage (0.0-1.0)
- "width_pct": width as percentage (0.0-1.0)
- "height_pct": height as percentage (0.0-1.0)

Return ONLY the JSON array, no other text."""

        response = self.analyze_screenshot(img, prompt, VISION_SYSTEM_PROMPT)
        if not response:
            return []

        try:
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                elements = json.loads(json_match.group())
                # Convert percentages to pixels
                screen_w, screen_h = self.screen.get_screen_size()
                for el in elements:
                    el["x"] = int(el.get("x_pct", 0) * screen_w)
                    el["y"] = int(el.get("y_pct", 0) * screen_h)
                return elements
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse UI elements: {e}")

        return []

    def read_text_from_area(
        self, img: Image.Image, area_description: str
    ) -> Optional[str]:
        """Read text from a specific area of the screen.

        Args:
            img: Screenshot.
            area_description: Description of the area (e.g., "title bar", "address bar").

        Returns:
            Extracted text, or None.
        """
        prompt = f"Read the text in the {area_description}. Return ONLY the text, nothing else."
        return self.analyze_screenshot(img, prompt)

    def describe_screen(self, img: Image.Image) -> Optional[str]:
        """Get a detailed description of what's on screen."""
        return self.analyze_screenshot(
            img,
            "Describe everything you see on this screen in detail. "
            "Include the application, window title, visible text, buttons, and layout.",
        )
