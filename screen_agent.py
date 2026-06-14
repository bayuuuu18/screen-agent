#!/usr/bin/env python3
"""
Screen Agent — AI Desktop Copilot
Main CLI entry point. Interactive mode and single-command mode.
"""

import argparse
import os
import sys

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.theme import Theme

# Load .env before anything else
from agent.utils import init_env
init_env()

from agent.core import ScreenAgent

console = Console(theme=Theme({
    "info": "cyan",
    "success": "green bold",
    "warning": "yellow bold",
    "error": "red bold",
    "command": "cyan bold",
}))

BANNER = r"""
  ____                            _
 / ___|  ___ _ __ ___  __ _ _ __ (_)_ __   __ _
 \___ \ / __| '__/ _ \/ _` | '_ \| | '_ \ / _` |
  ___) | (__| | |  __/ (_| | | | | | | | | (_| |
 |____/ \___|_|  \___|\__,_|_| |_|_|_| |_|\__, |
                                            |___/
    _                           _
   / \   __ _  ___ _ __   ___(_)_ __   __ _
  / _ \ / _` |/ _ \ '_ \ / __| | '_ \ / _` |
 / ___ \ (_| |  __/ | | | (__| | | | | (_| |
/_/   \_\__, |\___|_| |_|\___|_|_| |_|\__, |
        |___/                           |___/
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="screen-agent",
        description="AI desktop agent that sees your screen and controls your computer with natural language.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  screen-agent                              # Interactive mode
  screen-agent -c "open Notepad"            # Single command
  screen-agent --provider ollama            # Use local Ollama
  screen-agent --describe                   # Describe screen
  screen-agent --screenshot out.png         # Take screenshot
        """,
    )
    parser.add_argument(
        "-c", "--command",
        type=str,
        help="Execute a single command and exit.",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["openai", "ollama"],
        default=os.getenv("AI_PROVIDER", "openai"),
        help="AI provider to use (default: openai).",
    )
    parser.add_argument(
        "--model",
        type=str,
        help="Model name (default: gpt-4o for OpenAI, llava for Ollama).",
    )
    parser.add_argument(
        "--ollama-url",
        type=str,
        default=os.getenv("OLLAMA_BASE_URL"),
        help="Ollama API base URL.",
    )
    parser.add_argument(
        "--no-confirm",
        action="store_true",
        help="Skip safety confirmations (use with caution!).",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=int(os.getenv("MAX_STEPS_PER_TASK", "20")),
        help="Maximum steps per task (default: 20).",
    )
    parser.add_argument(
        "--describe",
        action="store_true",
        help="Take a screenshot and describe what's on screen.",
    )
    parser.add_argument(
        "--screenshot",
        type=str,
        metavar="PATH",
        help="Take a screenshot and save to PATH.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="screen-agent 0.1.0",
    )
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.debug:
        os.environ["SCREEN_AGENT_DEBUG"] = "1"

    # Show banner in interactive mode
    if not args.command and not args.describe and not args.screenshot:
        console.print(BANNER, style="bold cyan")
        console.print(
            "  [dim]v0.1.0 — AI Desktop Copilot[/dim]\n"
            "  [dim]Type a command, or 'help' for special commands.[/dim]\n"
        )

    # Initialize the agent
    try:
        agent = ScreenAgent(
            provider=args.provider,
            model=args.model,
            ollama_url=args.ollama_url,
            confirm_dangerous=not args.no_confirm,
            max_steps=args.max_steps,
        )
    except Exception as e:
        console.print(f"[error]Failed to initialize agent: {e}[/error]")
        console.print("[dim]Make sure you have set your API key in .env[/dim]")
        sys.exit(1)

    # Screenshot mode
    if args.screenshot:
        agent.take_screenshot(args.screenshot)
        return

    # Describe mode
    if args.describe:
        agent.describe_screen()
        return

    # Single command mode
    if args.command:
        try:
            result = agent.execute(args.command, auto_confirm=args.no_confirm)
            console.print(f"\n[success]{result}[/success]")
        except KeyboardInterrupt:
            console.print("\n[warning]Interrupted.[/warning]")
        except Exception as e:
            console.print(f"[error]Error: {e}[/error]")
            if args.debug:
                import traceback
                traceback.print_exc()
        return

    # Interactive mode
    agent.interactive()


if __name__ == "__main__":
    main()
