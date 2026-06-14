"""
Task planning: break natural language commands into atomic actions.
Supports multi-step workflows.
"""

import os
import json
import re
from typing import List, Dict, Optional

from agent.utils import setup_logger

logger = setup_logger(__name__)

PLANNING_SYSTEM_PROMPT = """You are a task planner for a desktop automation agent.
Your job is to break down natural language commands into a sequence of atomic actions.

Available action types:
1. click — Click at coordinates or on an element. Fields: type, target (element description), x, y
2. double_click — Double-click. Fields: type, target, x, y
3. right_click — Right-click. Fields: type, target, x, y
4. type — Type text. Fields: type, text
5. hotkey — Press keyboard shortcut. Fields: type, keys (list of key names)
6. press — Press a single key. Fields: type, key
7. scroll — Scroll. Fields: type, amount (positive=up, negative=down), x, y
8. drag — Drag from point to point. Fields: type, x1, y1, x2, y2
9. wait — Wait for something to happen. Fields: type, seconds

Rules:
- Each step MUST have a "description" (human-readable) and "action" (the action dict).
- Use "target" with a clear element description when you don't know exact coordinates.
  The vision AI will find the element on screen.
- Be specific with element descriptions (e.g., "Google search bar" not just "text field").
- Account for wait times after loading (open browser, click link, etc.).
- For typing in a field, first click on it, then type.
- ALWAYS include a "wait" step after actions that trigger loading.

Return ONLY a JSON array of steps. Example:
[
  {
    "description": "Click the Start button",
    "action": {"type": "click", "target": "Windows Start button in bottom-left"}
  },
  {
    "description": "Wait for Start menu to open",
    "action": {"type": "wait", "seconds": 0.5}
  },
  {
    "description": "Type 'chrome' in the search bar",
    "action": {"type": "type", "text": "chrome"}
  }
]"""


class TaskPlanner:
    """Breaks natural language commands into executable action sequences."""

    def __init__(
        self,
        provider: str = "openai",
        model: Optional[str] = None,
        ollama_url: Optional[str] = None,
    ):
        self.provider = provider.lower()

        if self.provider == "openai":
            self.model = model or "gpt-4o"
            try:
                from openai import OpenAI
                self.client = OpenAI()
            except ImportError:
                raise ImportError("openai package required. pip install openai")
        elif self.provider == "ollama":
            self.model = model or "llama3"
            self.ollama_url = ollama_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        else:
            raise ValueError(f"Unknown provider: {provider}")

    def create_plan(self, command: str) -> List[Dict]:
        """Create an action plan from a natural language command.

        Args:
            command: Natural language instruction.

        Returns:
            List of step dicts, each with 'description' and 'action' keys.
            Returns empty list on failure.
        """
        logger.info(f"Creating plan for: {command}")

        # Try quick shortcuts for simple commands first
        shortcut = self._try_shortcut(command)
        if shortcut:
            return shortcut

        # Use LLM for complex planning
        if self.provider == "openai":
            return self._plan_openai(command)
        else:
            return self._plan_ollama(command)

    def _try_shortcut(self, command: str) -> Optional[List[Dict]]:
        """Handle simple common commands without an LLM call."""
        cmd = command.lower().strip()

        # "press enter" / "press escape" etc.
        press_match = re.match(r"press\s+(enter|escape|tab|space|backspace|delete)", cmd)
        if press_match:
            key = press_match.group(1)
            return [
                {"description": f"Press {key}", "action": {"type": "press", "key": key}}
            ]

        # "type <text>"
        type_match = re.match(r"type\s+['\"](.+?)['\"]", cmd)
        if type_match:
            text = type_match.group(1)
            return [
                {"description": f"Type: {text}", "action": {"type": "type", "text": text}}
            ]

        # "scroll up" / "scroll down"
        if "scroll up" in cmd:
            return [{"description": "Scroll up", "action": {"type": "scroll", "amount": 5}}]
        if "scroll down" in cmd:
            return [{"description": "Scroll down", "action": {"type": "scroll", "amount": -5}}]

        return None  # No shortcut — use LLM

    def _plan_openai(self, command: str) -> List[Dict]:
        """Create plan using OpenAI API."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": PLANNING_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Create a plan for: {command}"},
                ],
                max_tokens=2000,
                temperature=0.1,
            )
            content = response.choices[0].message.content or ""
            return self._parse_plan(content)
        except Exception as e:
            logger.error(f"OpenAI planning error: {e}")
            return []

    def _plan_ollama(self, command: str) -> List[Dict]:
        """Create plan using Ollama."""
        try:
            import requests

            prompt = f"{PLANNING_SYSTEM_PROMPT}\n\nUser command: {command}\n\nReturn the JSON plan:"
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
                timeout=120,
            )
            response.raise_for_status()
            content = response.json().get("response", "")
            return self._parse_plan(content)
        except Exception as e:
            logger.error(f"Ollama planning error: {e}")
            return []

    def _parse_plan(self, text: str) -> List[Dict]:
        """Parse a JSON plan from LLM response text.

        Args:
            text: Raw response from LLM.

        Returns:
            List of parsed steps.
        """
        try:
            # Find JSON array in the response
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                steps = json.loads(json_match.group())
                # Validate steps
                validated = []
                for step in steps:
                    if "description" in step and "action" in step:
                        action = step["action"]
                        if "type" in action:
                            validated.append(step)
                            continue
                    logger.warning(f"Invalid step skipped: {step}")

                if validated:
                    logger.info(f"Parsed {len(validated)} steps")
                    return validated

            logger.error(f"Failed to parse plan from response")
            return []

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            return []

    def refine_plan(self, plan: List[Dict], feedback: str) -> List[Dict]:
        """Refine a plan based on feedback (e.g., a step failed).

        Args:
            plan: Current plan.
            feedback: What went wrong or what needs to change.

        Returns:
            Updated plan.
        """
        plan_text = json.dumps(plan, indent=2)
        prompt = (
            f"Current plan:\n{plan_text}\n\n"
            f"Feedback: {feedback}\n\n"
            f"Update the plan to address this feedback. Return the updated JSON plan."
        )

        if self.provider == "openai":
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": PLANNING_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=2000,
                    temperature=0.1,
                )
                content = response.choices[0].message.content or ""
                return self._parse_plan(content)
            except Exception as e:
                logger.error(f"Plan refinement error: {e}")
                return plan
        return plan
