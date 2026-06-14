"""
Mouse & keyboard control: click, double-click, right-click, type text,
hotkeys, scroll, drag. Coordinate-based and element-based actions.
"""

import time
from typing import Optional

import pyautogui

from agent.utils import setup_logger

logger = setup_logger(__name__)

# Safety: enable failsafe (move mouse to corner to abort)
pyautogui.PAUSE = 0.05
pyautogui.FAILSAFE = True


class MouseKeyboard:
    """Controls mouse and keyboard input via pyautogui."""

    def __init__(self, speed: float = 0.5, pause: float = 0.05):
        self.speed = speed
        self.pause = pause
        pyautogui.PAUSE = pause

    # ── Mouse Actions ──────────────────────────────────────────────

    def click(self, x: int, y: int, button: str = "left") -> None:
        logger.info(f"Click ({x}, {y}) button={button}")
        pyautogui.click(x, y, button=button)
        time.sleep(self.pause)

    def double_click(self, x: int, y: int) -> None:
        logger.info(f"Double-click ({x}, {y})")
        pyautogui.doubleClick(x, y)
        time.sleep(self.pause)

    def right_click(self, x: int, y: int) -> None:
        logger.info(f"Right-click ({x}, {y})")
        pyautogui.rightClick(x, y)
        time.sleep(self.pause)

    def middle_click(self, x: int, y: int) -> None:
        logger.info(f"Middle-click ({x}, {y})")
        pyautogui.middleClick(x, y)
        time.sleep(self.pause)

    def move_to(self, x: int, y: int, duration: Optional[float] = None) -> None:
        dur = duration if duration is not None else self.speed
        logger.info(f"Move to ({x}, {y}) duration={dur}")
        pyautogui.moveTo(x, y, duration=dur)

    def hover(self, x: int, y: int) -> None:
        self.move_to(x, y, duration=0.3)

    def drag(
        self,
        x1: int, y1: int,
        x2: int, y2: int,
        duration: float = 0.5,
        button: str = "left",
    ) -> None:
        logger.info(f"Drag ({x1},{y1}) -> ({x2},{y2})")
        pyautogui.moveTo(x1, y1, duration=0.2)
        pyautogui.mouseDown(button=button)
        pyautogui.moveTo(x2, y2, duration=duration)
        pyautogui.mouseUp(button=button)
        time.sleep(self.pause)

    def scroll(self, amount: int, x: Optional[int] = None, y: Optional[int] = None) -> None:
        if x is not None and y is not None:
            pyautogui.moveTo(x, y, duration=0.1)
        logger.info(f"Scroll {amount}")
        pyautogui.scroll(amount)
        time.sleep(self.pause)

    def scroll_down(self, amount: int = 5) -> None:
        self.scroll(-abs(amount))

    def scroll_up(self, amount: int = 5) -> None:
        self.scroll(abs(amount))

    def get_position(self) -> tuple:
        pos = pyautogui.position()
        return (pos.x, pos.y)

    # ── Keyboard Actions ───────────────────────────────────────────

    def type_text(self, text: str, interval: float = 0.02) -> None:
        logger.info(f"Type: {text[:80]}{'...' if len(text) > 80 else ''}")
        pyautogui.typewrite(text, interval=interval)
        time.sleep(self.pause)

    def press_key(self, key: str) -> None:
        logger.info(f"Press key: {key}")
        pyautogui.press(key)
        time.sleep(self.pause)

    def hotkey(self, *keys: str) -> None:
        logger.info(f"Hotkey: {'+'.join(keys)}")
        pyautogui.hotkey(*keys)
        time.sleep(self.pause)

    def key_down(self, key: str) -> None:
        logger.info(f"Key down: {key}")
        pyautogui.keyDown(key)

    def key_up(self, key: str) -> None:
        logger.info(f"Key up: {key}")
        pyautogui.keyUp(key)

    # ── Compound Actions ───────────────────────────────────────────

    def click_and_type(self, x: int, y: int, text: str, press_enter: bool = False) -> None:
        self.click(x, y)
        time.sleep(0.1)
        self.type_text(text)
        if press_enter:
            time.sleep(0.05)
            self.press_key("enter")

    def select_all_and_type(self, text: str) -> None:
        self.hotkey("ctrl", "a")
        time.sleep(0.05)
        self.type_text(text)

    def clear_field(self) -> None:
        self.hotkey("ctrl", "a")
        time.sleep(0.05)
        self.press_key("delete")

    def press_enter(self) -> None:
        self.press_key("enter")

    def press_escape(self) -> None:
        self.press_key("escape")

    def press_tab(self) -> None:
        self.press_key("tab")

    def switch_window(self) -> None:
        self.hotkey("alt", "tab")

    def close_window(self) -> None:
        self.hotkey("alt", "f4")

    def copy(self) -> None:
        self.hotkey("ctrl", "c")

    def paste(self) -> None:
        self.hotkey("ctrl", "v")

    def undo(self) -> None:
        self.hotkey("ctrl", "z")

    def save(self) -> None:
        self.hotkey("ctrl", "s")
