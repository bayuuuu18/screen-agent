#!/usr/bin/env python3
"""
Basic usage examples for Screen Agent.
Demonstrates common commands and programmatic API usage.
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.core import ScreenAgent
from agent.screen import ScreenCapture
from agent.controller import MouseKeyboard


def example_describe_screen():
    """Take a screenshot and describe what's visible."""
    agent = ScreenAgent(provider="openai")
    description = agent.describe_screen()
    print(f"\nScreen contents:\n{description}")


def example_simple_commands():
    """Execute simple natural language commands."""
    agent = ScreenAgent(provider="openai")

    # Single atomic commands
    commands = [
        "press enter",
        "take a screenshot",
        "scroll down",
    ]

    for cmd in commands:
        print(f"\n> {cmd}")
        result = agent.execute(cmd)
        print(f"Result: {result}")


def example_programmatic_control():
    """Direct control without the AI planner."""
    screen = ScreenCapture()
    mk = MouseKeyboard()

    # Take and save a screenshot
    img = screen.capture_full()
    img.save("my_screenshot.png")
    print(f"Screenshot saved: {img.size}")

    # Get screen dimensions
    width, height = screen.get_screen_size()
    print(f"Screen: {width}x{height}")

    # Click at center of screen
    center_x, center_y = width // 2, height // 2
    mk.click(center_x, center_y)

    # Type some text
    mk.type_text("Hello from Screen Agent!")
    mk.press_enter()

    # Use keyboard shortcuts
    mk.hotkey("ctrl", "a")  # Select all
    mk.hotkey("ctrl", "c")  # Copy

    # Scroll
    mk.scroll_down(3)

    # Get current mouse position
    x, y = mk.get_position()
    print(f"Mouse at: ({x}, {y})")


def example_screenshot_ocr():
    """Capture screen and extract text via OCR."""
    screen = ScreenCapture()

    img = screen.capture_full()
    text = screen.extract_text(img)

    if text:
        print(f"Text on screen:\n{text[:500]}")
    else:
        print("No text found (or OCR not available)")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Screen Agent Examples")
    parser.add_argument(
        "example",
        choices=["describe", "commands", "control", "ocr"],
        help="Which example to run",
    )
    args = parser.parse_args()

    examples = {
        "describe": example_describe_screen,
        "commands": example_simple_commands,
        "control": example_programmatic_control,
        "ocr": example_screenshot_ocr,
    }

    examples[args.example]()
