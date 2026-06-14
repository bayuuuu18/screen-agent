"""
Main agent loop: capture screen → analyze with vision AI → plan action → execute.
Supports multi-step tasks with memory and safety checks.
"""

import time
import json
from typing import Optional, Callable

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from agent.screen import ScreenCapture
from agent.controller import MouseKeyboard
from agent.vision import VisionAnalyzer
from agent.planner import TaskPlanner
from agent.memory import AgentMemory
from agent.utils import setup_logger, truncate_text

console = Console()
logger = setup_logger(__name__)

# Actions that require user confirmation
DANGEROUS_KEYWORDS = [
    "delete", "remove", "send email", "submit", "purchase",
    "buy", "pay", "transfer", "format", "shutdown", "restart",
    "sign out", "log out", "close all", "kill process",
]


class ScreenAgent:
    """Main AI desktop agent that orchestrates screen capture, vision analysis,
    planning, and action execution."""

    def __init__(
        self,
        provider: str = "openai",
        model: Optional[str] = None,
        ollama_url: Optional[str] = None,
        confirm_dangerous: bool = True,
        max_steps: int = 20,
        mouse_speed: float = 0.5,
        screenshot_scale: float = 0.5,
        on_step: Optional[Callable] = None,
    ):
        self.screen = ScreenCapture(scale=screenshot_scale)
        self.controller = MouseKeyboard(speed=mouse_speed)
        self.vision = VisionAnalyzer(
            provider=provider, model=model, ollama_url=ollama_url
        )
        self.planner = TaskPlanner(provider=provider, model=model, ollama_url=ollama_url)
        self.memory = AgentMemory()
        self.confirm_dangerous = confirm_dangerous
        self.max_steps = max_steps
        self.on_step = on_step  # callback(step_num, total, action_desc)

    def execute(self, command: str, auto_confirm: bool = False) -> str:
        """Execute a natural language command by planning and running steps.

        Args:
            command: Natural language instruction (e.g. "open Chrome and go to google.com")
            auto_confirm: Skip safety confirmations

        Returns:
            Summary string of what was accomplished.
        """
        console.print(
            Panel(f"[bold cyan]Command:[/bold cyan] {command}", title="🤖 Screen Agent")
        )

        # Step 1: Break command into high-level steps
        with console.status("[bold green]Planning steps..."):
            plan = self.planner.create_plan(command)

        if not plan:
            return "❌ Could not create a plan for that command."

        console.print(f"\n[bold]📋 Plan:[/bold] {len(plan)} steps")
        for i, step in enumerate(plan, 1):
            console.print(f"  [{i}] {step['description']}")
        console.print()

        # Step 2: Execute each step
        results = []
        for step_num, step in enumerate(plan, 1):
            if self.memory.is_looping(step["action"]):
                console.print("[yellow]⚠️  Loop detected — skipping repeated action.[/yellow]")
                results.append("Skipped (loop)")
                continue

            if step_num > self.max_steps:
                console.print("[red]⛔ Max steps reached. Stopping.[/red]")
                break

            # Safety check
            if self.confirm_dangerous and not auto_confirm:
                if self._is_dangerous(step["description"]):
                    if not self._ask_confirmation(step["description"]):
                        console.print("[yellow]⏭️  Skipped by user.[/yellow]")
                        results.append("Skipped (user)")
                        continue

            # Execute the step
            result = self._execute_step(step_num, len(plan), step)
            results.append(result)

            self.memory.record_action(step["action"], result)

            # Brief pause between steps for screen to update
            time.sleep(0.8)

        summary = f"✅ Completed {len(results)} steps."
        console.print(f"\n[bold green]{summary}[/bold green]")
        return summary

    def _execute_step(self, step_num: int, total: int, step: dict) -> str:
        """Execute a single planned step."""
        action = step["action"]
        desc = step["description"]

        if self.on_step:
            self.on_step(step_num, total, desc)

        console.print(
            f"[bold cyan][{step_num}/{total}][/bold cyan] {desc}"
        )

        # Take a fresh screenshot for context
        with console.status("[dim]📸 Capturing screen..."):
            screenshot = self.screen.capture_full()

        # Analyze the current screen state
        with console.status("[dim]🔍 Analyzing..."):
            screen_context = self.vision.analyze_screenshot(
                screenshot, f"Current task: {desc}"
            )

        # If the action needs coordinate info from the vision model
        if action["type"] in ("click", "double_click", "right_click", "hover"):
            target = action.get("target", "")
            coords = self.vision.find_element(screenshot, target)
            if coords:
                action["x"], action["y"] = coords

        # Execute the low-level action
        result = self._dispatch_action(action)

        # Check if we reached the goal
        time.sleep(0.5)
        verify_screenshot = self.screen.capture_full()
        verification = self.vision.analyze_screenshot(
            verify_screenshot, f"Did we successfully: {desc}? Answer yes or no and explain."
        )

        if verification and "yes" in verification.lower():
            console.print(f"  [green]✓[/green] {desc}")
        else:
            console.print(f"  [yellow]?[/yellow] {desc} — may not have completed as expected")

        return result

    def _dispatch_action(self, action: dict) -> str:
        """Dispatch a low-level action to the controller."""
        action_type = action.get("type", "")
        logger.info(f"Dispatching action: {json.dumps(action)}")

        try:
            if action_type == "click":
                x, y = action.get("x", 0), action.get("y", 0)
                console.print(f"  [dim]🖱️  Click ({x}, {y})[/dim]")
                self.controller.click(x, y)
                return f"Clicked ({x}, {y})"

            elif action_type == "double_click":
                x, y = action.get("x", 0), action.get("y", 0)
                console.print(f"  [dim]🖱️  Double-click ({x}, {y})[/dim]")
                self.controller.double_click(x, y)
                return f"Double-clicked ({x}, {y})"

            elif action_type == "right_click":
                x, y = action.get("x", 0), action.get("y", 0)
                console.print(f"  [dim]🖱️  Right-click ({x}, {y})[/dim]")
                self.controller.right_click(x, y)
                return f"Right-clicked ({x}, {y})"

            elif action_type == "type":
                text = action.get("text", "")
                console.print(f"  [dim]⌨️  Typing: {truncate_text(text, 60)}[/dim]")
                self.controller.type_text(text)
                return f"Typed: {text}"

            elif action_type == "hotkey":
                keys = action.get("keys", [])
                console.print(f"  [dim]⌨️  Hotkey: {'+'.join(keys)}[/dim]")
                self.controller.hotkey(*keys)
                return f"Pressed: {'+'.join(keys)}"

            elif action_type == "scroll":
                amount = action.get("amount", 3)
                x, y = action.get("x"), action.get("y")
                console.print(f"  [dim]🖱️  Scroll {amount}[/dim]")
                self.controller.scroll(amount, x, y)
                return f"Scrolled {amount}"

            elif action_type == "drag":
                x1, y1 = action.get("x1", 0), action.get("y1", 0)
                x2, y2 = action.get("x2", 0), action.get("y2", 0)
                console.print(f"  [dim]🖱️  Drag ({x1},{y1}) → ({x2},{y2})[/dim]")
                self.controller.drag(x1, y1, x2, y2)
                return f"Dragged ({x1},{y1}) → ({x2},{y2})"

            elif action_type == "wait":
                seconds = action.get("seconds", 1)
                console.print(f"  [dim]⏳ Waiting {seconds}s...[/dim]")
                time.sleep(seconds)
                return f"Waited {seconds}s"

            elif action_type == "press":
                key = action.get("key", "enter")
                console.print(f"  [dim]⌨️  Press: {key}[/dim]")
                self.controller.press_key(key)
                return f"Pressed {key}"

            else:
                console.print(f"  [red]Unknown action type: {action_type}[/red]")
                return f"Unknown action: {action_type}"

        except Exception as e:
            logger.error(f"Action failed: {e}")
            console.print(f"  [red]❌ Error: {e}[/red]")
            return f"Error: {e}"

    def _is_dangerous(self, description: str) -> bool:
        """Check if an action might be dangerous."""
        desc_lower = description.lower()
        return any(kw in desc_lower for kw in DANGEROUS_KEYWORDS)

    def _ask_confirmation(self, description: str) -> bool:
        """Ask user to confirm a dangerous action."""
        console.print(
            f"\n  [bold yellow]⚠️  DANGEROUS ACTION:[/bold yellow] {description}"
        )
        response = console.input("  [bold]Execute? (y/N): [/bold]")
        return response.strip().lower() in ("y", "yes")

    def take_screenshot(self, save_path: Optional[str] = None) -> str:
        """Take a screenshot and optionally save it.

        Returns:
            Base64 encoded screenshot string.
        """
        screenshot = self.screen.capture_full()
        if save_path:
            screenshot.save(save_path)
            console.print(f"[green]Screenshot saved to {save_path}[/green]")
        return self.screen.to_base64(screenshot)

    def describe_screen(self) -> str:
        """Take a screenshot and describe what's on screen."""
        screenshot = self.screen.capture_full()
        with console.status("[bold green]Analyzing screen..."):
            description = self.vision.analyze_screenshot(screenshot, "Describe everything you see on this screen in detail.")
        console.print(Panel(description or "Could not analyze screen.", title="👁️ Screen Description"))
        return description or ""

    def interactive(self):
        """Run in interactive mode with a REPL loop."""
        console.print(
            Panel(
                "[bold green]Screen Agent v0.1.0[/bold green]\n"
                "Type a command or 'quit' to exit.\n"
                "Special commands: /screenshot, /describe, /memory, /clear",
                title="🤖 Interactive Mode",
            )
        )

        while True:
            try:
                user_input = console.input("\n[bold cyan]> [/bold cyan]").strip()
            except (EOFError, KeyboardInterrupt):
                console.print("\n[dim]Goodbye![/dim]")
                break

            if not user_input:
                continue

            if user_input.lower() in ("quit", "exit", "q"):
                console.print("[dim]Goodbye![/dim]")
                break

            if user_input == "/screenshot":
                self.take_screenshot("screenshot.png")
                continue

            if user_input == "/describe":
                self.describe_screen()
                continue

            if user_input == "/memory":
                self.memory.print_history()
                continue

            if user_input == "/clear":
                self.memory.clear()
                console.print("[green]Memory cleared.[/green]")
                continue

            # Execute the command
            try:
                self.execute(user_input)
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                logger.exception("Command execution failed")
