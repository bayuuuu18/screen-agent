#!/usr/bin/env python3
"""
Multi-step workflow demo for Screen Agent.
Shows how to chain complex tasks together.
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.core import ScreenAgent


def workflow_google_search(query: str):
    """Open a browser, navigate to Google, and search.

    Args:
        query: Search query string.
    """
    agent = ScreenAgent(provider="openai")

    # Multi-step: the planner breaks this into atomic actions
    result = agent.execute(
        f"Open Chrome browser, go to google.com, and search for '{query}'"
    )
    print(result)


def workflow_write_note(text: str):
    """Open Notepad and type a note.

    Args:
        text: Text to write in the note.
    """
    agent = ScreenAgent(provider="openai")

    result = agent.execute(
        f"Open Notepad, type the following text: '{text}', "
        f"then save the file with Ctrl+S"
    )
    print(result)


def workflow_copy_paste():
    """Demonstrate a copy-paste workflow."""
    agent = ScreenAgent(provider="openai")

    steps = [
        "Open Notepad",
        "Type 'This is line one'",
        "Press enter",
        "Type 'This is line two'",
        "Press enter",
        "Type 'This is line three'",
        "Press Ctrl+A to select all",
        "Press Ctrl+C to copy",
        "Press Ctrl+N to open a new file",
        "Press Ctrl+V to paste",
    ]

    for step in steps:
        result = agent.execute(step)
        print(f"  ✓ {step}")
        time.sleep(0.5)


def workflow_multi_app():
    """Demonstrate working across multiple applications."""
    agent = ScreenAgent(provider="openai")

    # This is a complex workflow that requires switching between apps
    commands = [
        "Open Calculator and compute 42 * 17",
        "Remember the result",
        "Switch to Notepad (Alt+Tab)",
        "Type the calculation result",
    ]

    for cmd in commands:
        print(f"\n> {cmd}")
        result = agent.execute(cmd)
        print(f"  {result}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Screen Agent Workflow Demos")
    parser.add_argument(
        "workflow",
        choices=["google", "note", "copypaste", "multiapp"],
        help="Which workflow to run",
    )
    parser.add_argument(
        "--query",
        type=str,
        default="screen-agent github",
        help="Search query for the Google workflow",
    )
    parser.add_argument(
        "--text",
        type=str,
        default="Hello from Screen Agent!\nThis note was typed by an AI.",
        help="Text for the note workflow",
    )
    args = parser.parse_args()

    workflows = {
        "google": lambda: workflow_google_search(args.query),
        "note": lambda: workflow_write_note(args.text),
        "copypaste": workflow_copy_paste,
        "multiapp": workflow_multi_app,
    }

    print(f"Running workflow: {args.workflow}")
    print("=" * 50)
    workflows[args.workflow]()
