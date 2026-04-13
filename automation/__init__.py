"""Windows desktop automation framework.

Two modes of use:
  - Explore mode: scan() returns an indexed list, reference elements by index
  - Stable mode: scan_ids() returns a dict keyed by AutomationId

All coordinates are window-relative. Physical clicks are performed via pyautogui.
"""

from automation.scanner import scan, scan_ids, print_items, Element
from automation.actions import (
    click, click_at, double_click, right_click,
    type_text, press_key, wait, screenshot, get_text,
)
from automation.windows import focus_window, wait_for_window, list_windows
from automation.colors import get_color, get_color_at, color_matches

__all__ = [
    # Scanner
    'scan', 'scan_ids', 'print_items', 'Element',
    # Actions
    'click', 'click_at', 'double_click', 'right_click',
    'type_text', 'press_key', 'wait', 'screenshot', 'get_text',
    # Windows
    'focus_window', 'wait_for_window', 'list_windows',
    # Colors
    'get_color', 'get_color_at', 'color_matches',
]
