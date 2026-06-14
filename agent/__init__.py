"""
Screen Agent — AI-powered desktop automation that sees your screen and controls
your computer with natural language commands.

Usage:
    from agent.core import ScreenAgent

    agent = ScreenAgent()
    result = agent.execute("open Notepad and type Hello World")
"""

__version__ = "0.1.0"
__author__ = "bayuuuu18"

from agent.core import ScreenAgent
from agent.screen import ScreenCapture
from agent.controller import MouseKeyboard
from agent.vision import VisionAnalyzer
from agent.planner import TaskPlanner
from agent.memory import AgentMemory

__all__ = [
    "ScreenAgent",
    "ScreenCapture",
    "MouseKeyboard",
    "VisionAnalyzer",
    "TaskPlanner",
    "AgentMemory",
]
