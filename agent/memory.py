"""
Short-term memory: remember what was done, avoid loops, track task progress.
"""

import time
from typing import List, Dict, Optional
from collections import deque

from rich.console import Console
from rich.table import Table

from agent.utils import setup_logger

logger = setup_logger(__name__)
console = Console()

MAX_HISTORY = 50  # Keep last N actions
LOOP_THRESHOLD = 3  # Same action repeated N times = loop


class AgentMemory:
    """Tracks action history, detects loops, and maintains task context."""

    def __init__(self, max_history: int = MAX_HISTORY):
        self.history: deque = deque(maxlen=max_history)
        self.current_task: Optional[str] = None
        self.task_steps_done: int = 0
        self.task_steps_total: int = 0
        self._action_counts: Dict[str, int] = {}

    def record_action(self, action: Dict, result: str) -> None:
        """Record a completed action.

        Args:
            action: The action dict that was executed.
            result: The result string.
        """
        entry = {
            "timestamp": time.time(),
            "action": action,
            "result": result,
            "task": self.current_task,
        }
        self.history.append(entry)

        # Track action frequency for loop detection
        action_key = self._action_key(action)
        self._action_counts[action_key] = self._action_counts.get(action_key, 0) + 1

        self.task_steps_done += 1
        logger.debug(f"Recorded action: {action_key} → {result}")

    def is_looping(self, action: Dict) -> bool:
        """Check if an action has been repeated too many times.

        Args:
            action: The action about to be executed.

        Returns:
            True if this action seems to be looping.
        """
        action_key = self._action_key(action)
        count = self._action_counts.get(action_key, 0)

        if count >= LOOP_THRESHOLD:
            logger.warning(f"Loop detected: '{action_key}' has been done {count} times")
            return False  # Don't block — just warn. Agent may need to try harder.

        # Also check last N actions for repetition
        if len(self.history) >= 3:
            last_keys = [self._action_key(h["action"]) for h in list(self.history)[-3:]]
            if len(set(last_keys)) == 1 and last_keys[0] == action_key:
                logger.warning(f"Loop detected: same action repeated 3 times in a row")
                return True

        return False

    def set_task(self, task: str, total_steps: int = 0) -> None:
        """Set the current task context.

        Args:
            task: Task description.
            total_steps: Expected number of steps.
        """
        self.current_task = task
        self.task_steps_done = 0
        self.task_steps_total = total_steps
        logger.info(f"New task: {task} ({total_steps} steps)")

    def get_recent_actions(self, n: int = 10) -> List[Dict]:
        """Get the N most recent actions.

        Args:
            n: Number of actions to return.

        Returns:
            List of action history entries.
        """
        return list(self.history)[-n:]

    def get_context_summary(self) -> str:
        """Get a summary of recent actions for context.

        Returns:
            String summary of what has been done recently.
        """
        if not self.history:
            return "No actions taken yet."

        recent = list(self.history)[-5:]
        lines = []
        for entry in recent:
            action = entry["action"]
            action_type = action.get("type", "unknown")
            result = entry["result"]
            lines.append(f"- {action_type}: {result}")

        return "Recent actions:\n" + "\n".join(lines)

    def clear(self) -> None:
        """Clear all memory."""
        self.history.clear()
        self._action_counts.clear()
        self.current_task = None
        self.task_steps_done = 0
        self.task_steps_total = 0
        logger.info("Memory cleared")

    def print_history(self) -> None:
        """Print action history as a rich table."""
        table = Table(title="🧠 Agent Memory", show_lines=True)
        table.add_column("#", style="dim", width=4)
        table.add_column("Action", style="cyan")
        table.add_column("Result", style="green")
        table.add_column("Time", style="dim")

        for i, entry in enumerate(self.history, 1):
            action = entry["action"]
            action_str = f"{action.get('type', '?')} "
            if "target" in action:
                action_str += f"→ {action['target']}"
            elif "text" in action:
                action_str += f'→ "{action["text"][:40]}"'
            elif "key" in action:
                action_str += f"→ {action['key']}"
            elif "keys" in action:
                action_str += f"→ {'+'.join(action['keys'])}"

            ts = time.strftime("%H:%M:%S", time.localtime(entry["timestamp"]))
            table.add_row(str(i), action_str, entry["result"][:50], ts)

        if not self.history:
            table.add_row("", "No actions recorded", "", "")

        console.print(table)

    def _action_key(self, action: Dict) -> str:
        """Generate a string key for an action (for loop detection)."""
        action_type = action.get("type", "unknown")
        if action_type == "click":
            return f"click({action.get('x', '?')},{action.get('y', '?')})"
        elif action_type == "type":
            return f"type({action.get('text', '')[:30]})"
        elif action_type == "hotkey":
            return f"hotkey({'+'.join(action.get('keys', []))})"
        elif action_type == "press":
            return f"press({action.get('key', '?')})"
        elif action_type == "scroll":
            return f"scroll({action.get('amount', '?')})"
        else:
            return action_type
